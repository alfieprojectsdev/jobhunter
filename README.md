# JobHunter 🕵️‍♂️💼

JobHunter is a Python CLI tool that helps automate your job search by:

1. **Scraping company metadata** (names, websites, regions, remote status, careers URLs) from the open-source [`remoteintech/remote-jobs`](https://github.com/remoteintech/remote-jobs) repository.
2. **Crawling company careers pages** to collect actual job postings into a structured CSV.

It’s a practical tool for automating job discovery and also serves as a portfolio project demonstrating scraping, crawling, data cleaning, and automation.

---

## ✨ Features

 - **Two phases in one script**

   - `scrape-metadata`: Reads a local clone of `remoteintech/remote-jobs` and outputs `companies.csv`.
   - `crawl-jobs`: Visits each company’s careers page, extracts job postings, and saves them to `jobs.csv`.
 - **Polite by design**
   - Includes delays to avoid hammering servers.

 - **ATS-aware (extensible)**
   - Detects jobs by simple heuristics now, but can be extended to parse structured APIs from platforms like Greenhouse, Lever, or Workable.

 - **Maintainable architecture**
   - Small, testable functions for fetching, parsing, and exporting.
   - Heavy annotations for clarity and future extension.

 - **CSV outputs**
   - Easy to inspect, deduplicate, or feed into other tools.


---

## 🛠️ Requirements

 - Python 3.8+
 - Dependencies:

  ```bash
  pip install requests beautifulsoup4 pandas pytest
  ```

 - A local clone of the repo:

  ```bash
  git clone https://github.com/remoteintech/remote-jobs.git
  cd remote-jobs
  git pull
  ```

---

## 🚀 Usage

### Scrape Company Metadata (Phase 1)

Parse companies and save metadata to `companies.csv`.

```bash
python jobhunter.py scrape-metadata --repo ./remote-jobs
```

**Example `companies.csv` output:**

| name  | website                                      | region                                             | careers\_url                                                                         | remote\_status | company\_size |
| ----- | -------------------------------------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------ | -------------- | ------------- |
| Adeva | [https://adevait.com/](https://adevait.com/) | Asia, Africa, Europe, South America, United States | [https://adevait.com/careers/job-openings](https://adevait.com/careers/job-openings) | Fully remote   | 51–200        |

---

### Crawl Job Postings (Phase 2)

Visit each careers URL in `companies.csv`, attempt to extract job postings, and save to `jobs.csv`.

```bash
python jobhunter.py crawl-jobs
```

**Example `jobs.csv` output:**

| company | job\_title        | job\_url                                                               | scraped\_at          |
| ------- | ----------------- | ---------------------------------------------------------------------- | -------------------- |
| Adeva   | Frontend Engineer | [https://adevait.com/jobs/frontend](https://adevait.com/jobs/frontend) | 2025-08-29T09:15:42Z |
| Adeva   | Backend Engineer  | [https://adevait.com/jobs/backend](https://adevait.com/jobs/backend)   | 2025-08-29T09:15:42Z |

---

## 📂 Project Structure

```
jobhunter.py        # Main script (CLI entrypoint)
test_jobhunter.py   # Pytest test suite
companies.csv       # Output of Phase 1 (metadata)
jobs.csv            # Output of Phase 2 (job postings)
remote-jobs/        # Local clone of remoteintech/remote-jobs
```

---

## 🧪 Testing

The project includes a **Pytest test suite** (`test_jobhunter.py`) that covers:

 - **Unit tests**

   - Markdown link parsing
   - Company scraping from a fake local repo (happy path & edge cases)

 - **Integration tests**

   - `scrape-metadata` mode: verifies `companies.csv` is generated
   - `crawl-jobs` mode: monkeypatches `crawl_jobs` to simulate job postings, verifies `jobs.csv` output

Run tests with:

```bash
pytest -v
```

---

## ⚖️ Ethical & Legal Notes

 - GitHub’s Terms of Service discourage automated scraping of hosted files.

   - **Solution**: JobHunter parses **a local clone** of the repo (`git pull`) instead of fetching from GitHub servers.
 - Careers pages are scraped politely:

   - Delay between requests.
   - Graceful handling of broken links.
   - No authentication or bypassing of access controls.

---

## 🔮 Future Enhancements

 - **ATS-specific scrapers** for Greenhouse, Lever, Workable, Ashby (more reliable results).
 - **SQLite/Supabase storage** instead of CSV.
 - **Web dashboard** (Flask/FastAPI) to browse jobs interactively.
 - **Filters** for region, tech stack, or company size.

---

## 👤 Author

Alfie Pelicano -- I think and I code things | Bridging scientific workflows and modern web development