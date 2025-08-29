# test_jobhunter.py
import os
import tempfile
import shutil
import pytest
import pandas as pd
from pathlib import Path
from jobhunter import parse_markdown_links, scrape_companies, main

# -------------------------------
# UNIT TESTS
# -------------------------------

def test_parse_markdown_links_basic():
    text = "[Google](https://google.com) and [GitHub](https://github.com)"
    links = parse_markdown_links(text)
    assert links == [
        ("Google", "https://google.com"),
        ("GitHub", "https://github.com"),
    ]

def test_parse_markdown_links_empty():
    assert parse_markdown_links("No links here") == []


def make_fake_repo(tmp_path: Path):
    """
    Create a fake repo structure:
    README.md with one company entry,
    company-profiles/acme.md with metadata.
    """
    repo = tmp_path / "remote-jobs"
    profiles = repo / "company-profiles"
    profiles.mkdir(parents=True)

    readme = repo / "README.md"
    readme.write_text(
        "[Acme Corp](company-profiles/acme.md) | https://acme.com | Global\n"
    )

    profile = profiles / "acme.md"
    profile.write_text(
        """
        # Acme Corp

        ## Company size
        50-100

        ## Remote status
        Fully Remote

        Careers: [Jobs](https://acme.com/careers)
        """
    )

    return repo


def test_scrape_companies_success(tmp_path):
    repo = make_fake_repo(tmp_path)
    companies = scrape_companies(repo)
    assert len(companies) == 1
    c = companies[0]
    assert c["name"] == "Acme Corp"
    assert c["website"] == "https://acme.com"
    assert c["region"] == "Global"
    assert "company-profiles/acme.md" in c["profile_path"]
    assert c["careers_url"] == "https://acme.com/careers"
    assert c["company_size"] == "50-100"
    assert c["remote_status"] == "Fully Remote"


def test_scrape_companies_missing_readme(tmp_path, capsys):
    repo = tmp_path / "remote-jobs"
    repo.mkdir()
    companies = scrape_companies(repo)
    assert companies == []
    captured = capsys.readouterr()
    assert "Could not find README.md" in captured.out


def test_scrape_companies_missing_profile(tmp_path):
    repo = tmp_path / "remote-jobs"
    (repo / "company-profiles").mkdir(parents=True)
    readme = repo / "README.md"
    readme.write_text("[Ghost Co](company-profiles/ghost.md) | https://ghost.com | EU\n")

    companies = scrape_companies(repo)
    assert companies == []  # skips because profile file missing


# -------------------------------
# INTEGRATION TESTS (CLI)
# -------------------------------

def test_cli_scrape_metadata(monkeypatch, tmp_path):
    # Create fake repo and cd into it
    repo = make_fake_repo(tmp_path)

    # Point output files inside tmp_path
    monkeypatch.setattr("jobhunter.COMPANIES_FILE", tmp_path / "companies.csv")

    # Run CLI
    import sys
    sys.argv = ["jobhunter.py", "scrape-metadata", "--repo", str(repo)]
    main()

    # Check output CSV
    df = pd.read_csv(tmp_path / "companies.csv")
    assert "name" in df.columns
    assert df.iloc[0]["name"] == "Acme Corp"


def test_cli_crawl_jobs(monkeypatch, tmp_path):
    """
    Integration test for Phase 2:
    - Pretend we already scraped companies.csv
    - Monkeypatch crawl_jobs to return fake jobs
    - Run CLI crawl-jobs mode
    """
    # Prepare fake companies.csv
    companies_file = tmp_path / "companies.csv"
    df = pd.DataFrame([{
        "name": "Acme Corp",
        "website": "https://acme.com",
        "region": "Global",
        "profile_path": "company-profiles/acme.md",
        "careers_url": "https://acme.com/careers",
        "company_size": "50-100",
        "remote_status": "Fully Remote"
    }])
    df.to_csv(companies_file, index=False)

    # Point constants to tmp_path
    monkeypatch.setattr("jobhunter.COMPANIES_FILE", companies_file)
    monkeypatch.setattr("jobhunter.JOBS_FILE", tmp_path / "jobs.csv")

    # Fake crawl_jobs implementation
    def fake_crawl_jobs(companies):
        return [
            {
                "company": "Acme Corp",
                "job_title": "Backend Engineer",
                "job_url": "https://acme.com/jobs/123",
            },
            {
                "company": "Acme Corp",
                "job_title": "Frontend Engineer",
                "job_url": "https://acme.com/jobs/456",
            },
        ]

    monkeypatch.setattr("jobhunter.crawl_jobs", fake_crawl_jobs)

    # Run CLI crawl-jobs
    import sys
    sys.argv = ["jobhunter.py", "crawl-jobs"]
    main()

    # Check jobs.csv created
    jobs_df = pd.read_csv(tmp_path / "jobs.csv")
    assert set(jobs_df["job_title"]) == {"Backend Engineer", "Frontend Engineer"}
    assert all(jobs_df["company"] == "Acme Corp")
