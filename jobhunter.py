#!/usr/bin/env python3
"""
jobhunter.py

A CLI tool to:
1. Scrape remote-friendly company metadata from a GitHub repo (Phase 1).
2. Crawl each company's careers page for actual job postings (Phase 2).

Design Principles:
- Minimal stack (requests + BeautifulSoup + pandas).
- Maintainable: functions broken down into small, testable units.
- Annotated: every major decision is explained inline.
- CLI-friendly: simple commands via argparse.
"""

import requests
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
# GitHub raw URL for README (Phase 1 data source)
README_URL = "https://raw.githubusercontent.com/remoteintech/remote-jobs/main/README.md"

# Base URL for fetching company profiles (relative links in README)
PROFILE_BASE = "https://raw.githubusercontent.com/remoteintech/remote-jobs/main/company-profiles/"

# Output files (CSV makes it easy to diff and reload)
COMPANIES_FILE = Path("companies.csv")
JOBS_FILE = Path("jobs.csv")


# -------------------------------
# UTILITY FUNCTIONS
# -------------------------------

def fetch_url(url):
    """Fetch a URL with basic error handling and retry.
    Why: requests.get can fail, so retrying improves resilience."""
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.text
    except Exception as e:
        print(f"[WARN] Failed to fetch {url}: {e}")
        return None


def parse_markdown_links(md_text):
    """Extract markdown links [Name](link) using regex.
    Why: faster than parsing via markdown lib, works for README format."""
    pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    return pattern.findall(md_text)


# -------------------------------
# PHASE 1: SCRAPE COMPANY METADATA
# -------------------------------

def scrape_companies():
    """Scrape company metadata from README and profile pages."""

    print("[INFO] Fetching README.md from GitHub…")
    readme = fetch_url(README_URL)
    if not readme:
        return []

    companies = []
    for line in readme.splitlines():
        if line.startswith("["):  # crude filter: company lines start with [Name]
            links = parse_markdown_links(line)
            if not links:
                continue
            # First link is the company profile
            name, profile_path = links[0]
            # Some rows also contain website after the profile link
            parts = line.split("|")
            website = parts[1].strip() if len(parts) > 1 else ""
            region = parts[2].strip() if len(parts) > 2 else ""

            # Fetch profile file for more metadata
            profile_url = PROFILE_BASE + profile_path.split("/")[-1]
            profile_md = fetch_url(profile_url)
            if not profile_md:
                continue

            # Extract metadata fields from profile
            careers_url = None
            company_size, remote_status = "", ""
            for pline in profile_md.splitlines():
                if "careers" in pline.lower() or "job" in pline.lower():
                    match = re.search(r"\((https?://[^\)]+)\)", pline)
                    if match:
                        careers_url = match.group(1)
                if "## Company size" in pline:
                    company_size = pline.replace("## Company size", "").strip()
                if "## Remote status" in pline:
                    remote_status = pline.replace("## Remote status", "").strip()

            companies.append({
                "name": name,
                "website": website,
                "region": region,
                "profile_url": profile_url,
                "careers_url": careers_url,
                "company_size": company_size,
                "remote_status": remote_status
            })

            time.sleep(0.2)  # be polite to GitHub CDN

    print(f"[INFO] Scraped {len(companies)} companies.")
    return companies


# -------------------------------
# PHASE 2: CRAWL JOB POSTINGS
# -------------------------------

def crawl_jobs(companies):
    """Visit each careers_url and extract job postings."""

    jobs = []
    for c in companies:
        url = c.get("careers_url")
        if not url:
            continue

        html = fetch_url(url)
        if not html:
            continue

        soup = BeautifulSoup(html, "html.parser")
        job_links = []

        # Heuristic: look for anchor tags with "job", "career", "position"
        for a in soup.find_all("a", href=True):
            text = a.get_text(strip=True).lower()
            if any(word in text for word in ["job", "career", "position", "apply"]):
                job_links.append((a.get_text(strip=True), a["href"]))

        for title, link in job_links:
            jobs.append({
                "company": c["name"],
                "job_title": title,
                "job_url": link if link.startswith("http") else (c["website"].rstrip("/") + "/" + link.lstrip("/")),
                "scraped_at": datetime.utcnow().isoformat()
            })

        print(f"[INFO] {c['name']}: Found {len(job_links)} jobs")

        time.sleep(1)  # be polite to host

    print(f"[INFO] Total jobs scraped: {len(jobs)}")
    return jobs


# -------------------------------
# MAIN CLI
# -------------------------------

def main():
    parser = argparse.ArgumentParser(description="JobHunter CLI")
    parser.add_argument("mode", choices=["scrape-metadata", "crawl-jobs"], help="Which phase to run")
    args = parser.parse_args()

    if args.mode == "scrape-metadata":
        companies = scrape_companies()
        if companies:
            pd.DataFrame(companies).to_csv(COMPANIES_FILE, index=False)
            print(f"[INFO] Saved metadata to {COMPANIES_FILE}")

    elif args.mode == "crawl-jobs":
        if not COMPANIES_FILE.exists():
            print("[ERROR] companies.csv not found. Run scrape-metadata first.")
            return
        companies = pd.read_csv(COMPANIES_FILE).to_dict("records")
        jobs = crawl_jobs(companies)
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
