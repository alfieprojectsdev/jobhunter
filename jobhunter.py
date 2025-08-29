#!/usr/bin/env python3
"""
jobhunter.py

Phase 1 now works entirely from a local clone of the GitHub repo,
instead of scraping raw.githubusercontent.com.

Design Change:
- Input: local path to the `remoteintech/remote-jobs` repo.
- Safer (no ToS risk), faster (local disk reads), versionable (git pull).
"""

import re
import time
import argparse
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path

# -------------------------------
# CONFIGURATION
# -------------------------------
COMPANIES_FILE = Path("companies.csv")
JOBS_FILE = Path("jobs.csv")

# -------------------------------
# UTILITY FUNCTIONS
# -------------------------------

def parse_markdown_links(md_text):
    """Extract markdown links [Name](link)."""
    pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    return pattern.findall(md_text)


# -------------------------------
# PHASE 1: SCRAPE COMPANY METADATA
# -------------------------------

def scrape_companies(repo_path):
    """Scrape company metadata from a local clone of the repo."""
    readme_path = Path(repo_path) / "README.md"
    profiles_path = Path(repo_path) / "company-profiles"

    if not readme_path.exists():
        print(f"[ERROR] Could not find README.md at {readme_path}")
        return []

    companies = []
    print(f"[INFO] Reading companies from {readme_path}…")

    with open(readme_path, "r", encoding="utf-8") as f:
        readme = f.readlines()

    for line in readme:
        if line.startswith("["):  # crude filter: company lines
            links = parse_markdown_links(line)
            if not links:
                continue

            # First link is the company profile
            name, profile_rel = links[0]
            parts = line.split("|")
            website = parts[1].strip() if len(parts) > 1 else ""
            region = parts[2].strip() if len(parts) > 2 else ""

            # Profile markdown path
            profile_file = profiles_path / Path(profile_rel).name
            if not profile_file.exists():
                continue

            # Read profile metadata
            careers_url, company_size, remote_status = None, "", ""
            with open(profile_file, "r", encoding="utf-8") as pf:
                for pline in pf:
                    if "careers" in pline.lower() or "job" in pline.lower():
                        match = re.search(r"\((https?://[^\)]+)\)", pline)
                        if match:
                            careers_url = match.group(1)
                    if pline.startswith("## Company size"):
                        company_size = pline.replace("## Company size", "").strip()
                    if pline.startswith("## Remote status"):
                        remote_status = pline.replace("## Remote status", "").strip()

            companies.append({
                "name": name,
                "website": website,
                "region": region,
                "profile_path": str(profile_file),
                "careers_url": careers_url,
                "company_size": company_size,
                "remote_status": remote_status
            })

    print(f"[INFO] Scraped {len(companies)} companies from local repo.")
    return companies


# -------------------------------
# (Phase 2 crawler unchanged — still fetches jobs)
# -------------------------------
# ... keep crawl_jobs() here ...


# -------------------------------
# MAIN CLI
# -------------------------------

def main():
    parser = argparse.ArgumentParser(description="JobHunter CLI")
    parser.add_argument("mode", choices=["scrape-metadata", "crawl-jobs"], help="Which phase to run")
    parser.add_argument("--repo", default="./remote-jobs", help="Path to local repo clone")
    args = parser.parse_args()

    if args.mode == "scrape-metadata":
        companies = scrape_companies(args.repo)
        if companies:
            pd.DataFrame(companies).to_csv(COMPANIES_FILE, index=False)
            print(f"[INFO] Saved metadata to {COMPANIES_FILE}")

    elif args.mode == "crawl-jobs":
        if not COMPANIES_FILE.exists():
            print("[ERROR] companies.csv not found. Run scrape-metadata first.")
            return
        companies = pd.read_csv(COMPANIES_FILE).to_dict("records")
        jobs = crawl_jobs(companies)  # unchanged Phase 2
        if jobs:
            if JOBS_FILE.exists():
                old = pd.read_csv(JOBS_FILE)
                new = pd.DataFrame(jobs)
                combined = pd.concat([old, new]).drop_duplicates(subset=["company", "job_url"])
                combined.to_csv(JOBS_FILE, index=False)
            else:
                pd.DataFrame(jobs).to_csv(JOBS_FILE, index=False)
            print(f"[INFO] Saved jobs to {JOBS_FILE}")


if __name__ == "__main__":
    main()
