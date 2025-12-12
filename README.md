# Kijiji Apartment Scraper & Data Cleaning Pipeline

A complete data engineering pipeline for scraping apartment listings from Kijiji Canada (GTA region), cleaning the data, and preparing it for machine learning or analysis.

**📊 [View Live Data Report](https://satyadeep11singh.github.io/Kijiji-Scraper/Listing_Report.html)** ← Interactive HTML dashboard with statistics and visualizations

---

## Table of Contents

1. [Overview](#overview)
2. [Live Report](#live-report)
3. [Project Structure](#project-structure)
4. [Features](#features)
5. [Installation](#installation)
6. [Usage](#usage)
7. [File Descriptions](#file-descriptions)
8. [Data Flow](#data-flow)
9. [Output Data](#output-data)
10. [Troubleshooting](#troubleshooting)

---

## Live Report

**📊 Interactive Data Profile Report:**
- **URL**: https://satyadeep11singh.github.io/Kijiji-Scraper/Listing_Report.html
- **Content**: Statistical analysis, distributions, correlations, and missing data analysis
- **Generated**: Automatically by `profile_report.py`
- **Updated**: Run `python profile_report.py` locally and push changes to regenerate

---

## Overview

This project automates the collection and cleaning of apartment rental listings from Kijiji. It includes:

- **Web Scraper**: Fetches apartment listings from Kijiji's GTA search results
- **Data Cleaner**: Converts string data to numeric values and handles missing data
- **Data Profiler**: Generates interactive HTML reports of the cleaned data

**Region**: Greater Toronto Area (GTA), Canada  
**Data Source**: Kijiji.ca apartments-condos listings  
**Supported Pages**: 1-561 pages of search results  
**Languages**: Python 3.14

---

## Project Structure

```
scraper/
├── scraper.py                 # Web scraper - fetches apartment listings
├── cleaner.py                 # Data cleaning - converts strings to numeric values
├── profile_report.py          # Data profiler - generates HTML reports
├── requirements.txt           # Python package dependencies
├── README.md                  # This file
│
├── listings.csv               # Raw scraped data (output from scraper.py)
├── listings_cleaned.csv       # Cleaned data (output from cleaner.py)
└── Listing_Report.html        # Interactive data report (output from profile_report.py)
```

---

## Features

### Scraper (scraper.py)
- ✅ Multi-page scraping (supports 1-561 pages)
- ✅ Duplicate prevention using listing IDs
- ✅ Respectful rate limiting (2-second delay between pages)
- ✅ Realistic browser headers (avoids IP blocking)
- ✅ Extracts 8 key fields per listing
- ✅ Append mode for incremental scraping

### Cleaner (cleaner.py)
- ✅ Removes duplicate listings
- ✅ Converts formatted strings to numeric values:
  - Bedrooms: "2 bed" → 2
  - Price: "$1,650.00" → 1650.00
  - Square footage: "500 sqft" → 500
- ✅ Intelligent missing value imputation (mean-based)
- ✅ Feature engineering for ML readiness

### Data Profiler (profile_report.py)
- ✅ Generates interactive HTML reports
- ✅ Statistical summaries and distributions
- ✅ Missing value analysis
- ✅ Correlation matrices
- ✅ Distribution plots

---

## Installation

### 1. Prerequisites
- Python 3.14 (or 3.12/3.13 for ydata-profiling support)
- pip (Python package manager)

### 2. Install Dependencies

```bash
cd scraper
pip install -r requirements.txt
```

**What gets installed:**
- `requests` - HTTP requests for web scraping
- `beautifulsoup4` - HTML parsing
- `pandas` - Data manipulation
- `numpy` - Numerical computing
- `feature-engine` - Missing value imputation
- `matplotlib` - Data visualization

### 3. Optional: For Data Profiling

If you want to use the data profiler (ydata-profiling), you need Python < 3.14:

```bash
# Create separate Python 3.12/3.13 environment
python -m venv venv312
venv312\Scripts\activate
pip install ydata-profiling
```

---

## Usage

### Step 1: Scrape Apartment Listings

```bash
python scraper.py
```

**Interactive prompt:**
```
How many pages do you want to scrape? (1-561): 
```

Enter a number (recommended: start with 1-5 for testing)

**Output:**
- `listings.csv` - Raw scraped data (8 columns, ~46 listings per page)

**Example:**
```bash
# Scrape 5 pages (approximately 230 listings)
python scraper.py
# Input: 5

# Scrape 10 pages (approximately 460 listings) 
python scraper.py
# Input: 10
```

---

### Step 2: Clean the Data

```bash
python cleaner.py
```

**What it does:**
1. Loads `listings.csv`
2. Removes duplicate listings
3. Extracts numeric values from formatted strings
4. Imputes missing values using mean
5. Saves cleaned data to `listings_cleaned.csv`

**Output:**
```
================================================================================
DATA CLEANING COMPLETE
================================================================================

Total listings cleaned: 4110

Numeric columns created:
  - bed_number: 0 to 5
  - price_number: $1.00 to $489999.00
  - sqft_number: 0 to 8500

Cleaned data saved to: listings_cleaned.csv
================================================================================
```

---

### Step 3: Generate Data Profile Report (Optional)

```bash
python profile_report.py
```

**Note:** Requires Python 3.12 or 3.13 (not compatible with 3.14)

**Output:**
- `Listing_Report.html` - Interactive HTML report with:
  - Statistical summaries
  - Distribution charts
  - Missing value analysis
  - Correlation matrices
  - Data preview

**To view:**
```bash
# Open in your default browser
start Listing_Report.html  # Windows
open Listing_Report.html   # macOS
xdg-open Listing_Report.html  # Linux
```

---

## File Descriptions

### `scraper.py` (209 lines)
**Purpose:** Fetches apartment listings from Kijiji

**Main Function:**
- `extract_listings_from_div(soup)` - Parses HTML and extracts listing data

**Key Features:**
- Uses `data-testid` attributes for reliable HTML selectors
- Handles pagination with configurable page count
- Prevents duplicate listings using listing IDs
- 2-second delay between page requests

**Data Extracted:**
| Field | Example | Type |
|-------|---------|------|
| title | "Split-Level 2 Bedroom Apartment" | String |
| url | "https://www.kijiji.ca/v-apartments..." | String |
| location | "City of Toronto" | String |
| listing_id | "1729865723" | String |
| price | "$1,650.00" | String |
| bedrooms | "2 bed" | String |
| sqft | "500 sqft" | String |
| description | "First 200 characters..." | String |

---

### `cleaner.py` (75 lines)
**Purpose:** Converts raw data to numeric and handles missing values

**Process:**
1. Load `listings.csv`
2. Remove duplicates
3. Extract numeric values:
   - `bed_number` from `bedrooms`
   - `price_number` from `price`
   - `sqft_number` from `sqft`
4. Impute missing values with mean
5. Save to `listings_cleaned.csv`

**Output Columns:**
```
[title, url, location, listing_id, price, bedrooms, sqft, description,
 bed_number, price_number, sqft_number]
```

**Example Output:**
```
title                           | price  | bedrooms | sqft
----------------------------------------------------------
Skyliner - 1 BR Apartment       | $1,975 | 1 bed    | 590 sqft
Modern 2-BR Basement Apartment  | --     | 2.5 bed  | 1500 sqft
Newly Designed 2 Bdrm           | $3,125 | 2 bed    | N/A
```

---

### `profile_report.py` (25 lines)
**Purpose:** Generates interactive HTML data profile reports

**Output:** `Listing_Report.html`
- Generated by this script
- Opens in web browser
- Contains:
  - Variable statistics
  - Missing data analysis
  - Correlation heatmaps
  - Distribution plots
  - Sample data preview

**Requirements:** Python < 3.14 (ydata-profiling incompatible with 3.14)

---

### `requirements.txt`
**Purpose:** Specifies all Python package dependencies

**Main Dependencies:**
- `requests==2.31.0` - HTTP requests
- `beautifulsoup4==4.12.2` - HTML parsing
- `pandas==2.3.3` - Data manipulation
- `numpy==2.3.5` - Numerical computing
- `feature-engine>=1.6.0` - Data preprocessing
- `scikit-learn>=1.3.0` - Machine learning (future)
- `matplotlib==3.10.8` - Visualization
- ~~`ydata-profiling==4.6.4`~~ - **Incompatible with Python 3.14**

---

## Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. WEB SCRAPING                                             │
│    scraper.py                                              │
│    - Fetches Kijiji search results                         │
│    - Extracts HTML with BeautifulSoup                      │
│    - Parses listing divs                                  │
│    - Handles pagination                                    │
│    - Prevents duplicates                                   │
└─────────────────────────────────────────────────────────────┘
                            ↓
                    [listings.csv]
                    (8 columns, raw)
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. DATA CLEANING                                            │
│    cleaner.py                                              │
│    - Remove duplicates                                     │
│    - Convert strings to numeric                            │
│    - Impute missing values                                 │
│    - Feature engineering                                   │
└─────────────────────────────────────────────────────────────┘
                            ↓
                [listings_cleaned.csv]
                 (11 columns, clean)
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. DATA PROFILING (Optional)                               │
│    profile_report.py                                       │
│    - Statistical analysis                                  │
│    - Interactive visualization                             │
│    - HTML report generation                                │
└─────────────────────────────────────────────────────────────┘
                            ↓
              [Listing_Report.html]
             (Interactive web report)
                            ↓
        🌐 Published on GitHub Pages:
   https://satyadeep11singh.github.io/Kijiji-Scraper/
        Listing_Report.html
```

---

## Output Data

### listings.csv (Raw Data)
**Size:** ~46 listings per page

**Columns:**
| Column | Type | Example |
|--------|------|---------|
| title | String | "Skyliner - 1 Bedroom Apartment for Rent" |
| url | String | "https://www.kijiji.ca/v-apartments-condos/..." |
| location | String | "The Annex, Toronto" |
| listing_id | String | "1729865723" |
| price | String | "$1,975.00" |
| bedrooms | String | "1 bed" |
| sqft | String | "590 sqft" |
| description | String | "For a limited time - sign a new lease..." |

---

### listings_cleaned.csv (Cleaned Data)
**Size:** Variable (after deduplication)

**Additional Numeric Columns:**
| Column | Type | Range | Purpose |
|--------|------|-------|---------|
| bed_number | Int | 0-5 | Machine learning (bedrooms) |
| price_number | Float | $1-$489,999 | Machine learning (price analysis) |
| sqft_number | Float | 0-8,500 | Machine learning (size analysis) |

**Data Quality:**
- No duplicates (removed)
- Missing values imputed with mean
- Numeric columns ready for ML models
- 4,110+ total listings (as of latest run)

---

### Listing_Report.html (Data Profile)
**Generated by:** `profile_report.py`

**Live URL:** 🌐 https://satyadeep11singh.github.io/Kijiji-Scraper/Listing_Report.html

**Contains:**
- ✅ Dataset overview
- ✅ Statistical summaries (mean, median, std, min, max)
- ✅ Data type information
- ✅ Missing value analysis
- ✅ Distribution histograms
- ✅ Correlation matrices
- ✅ Sample data preview
- ✅ Interactive filters

**How to Update:**
1. Run `python profile_report.py` locally
2. This generates/updates `Listing_Report.html`
3. Commit and push changes:
   ```bash
   git add Listing_Report.html
   git commit -m "Update data report with latest listings"
   git push origin gh-pages
   ```
4. GitHub Pages will automatically update the live version

**Note:** Only generate on Python 3.12/3.13 (ydata-profiling not compatible with 3.14)

---

## Troubleshooting

### Issue: "No module named 'requests'"
**Solution:**
```bash
pip install requests
# Or install all dependencies:
pip install -r requirements.txt
```

### Issue: Scraper returns no listings
**Possible causes:**
1. **Network error** - Check internet connection
2. **IP blocked** - Kijiji may have blocked your IP. Wait 24 hours or use VPN.
3. **HTML changed** - Kijiji may have updated their website structure
4. **Timeout** - Increase timeout in scraper.py (line 145: `timeout=10`)

**Solution:**
```bash
# Test with 1 page first
python scraper.py  # Input: 1
```

### Issue: "ydata-profiling incompatible with Python 3.14"
**Cause:** ydata-profiling requires Python < 3.14

**Solutions:**
1. **Skip profiling** - Just use scraper.py and cleaner.py
2. **Use Python 3.12** - Downgrade Python or create separate 3.12 environment
3. **Use alternative profiler** - Use pandas_profiling or other tools

```bash
# Option: Create Python 3.12 environment just for profiling
python -m venv venv312
venv312\Scripts\activate
pip install ydata-profiling
python profile_report.py
```

### Issue: "Feature-engine not installed"
**Solution:**
```bash
pip install feature-engine
# Or:
pip install -r requirements.txt
```

### Issue: CSV has strange characters
**Cause:** Encoding mismatch when reading/writing CSV

**Solution:**
```python
# In cleaner.py, specify encoding:
df = pd.read_csv('listings.csv', encoding='utf-8')
```

### Issue: Scraper is slow
**Expected performance:**
- Page 1: ~3-5 seconds (includes 2-second wait)
- Each additional page: ~3-5 seconds
- 10 pages: ~40-50 seconds

**To speed up:**
- Remove 2-second delay (line 165 in scraper.py)
- Use smaller page count for testing

---

## Performance Metrics

| Metric | Value | Notes |
|--------|-------|-------|
| **Listings per page** | ~46 | Average from Kijiji search results |
| **Time per page** | 3-5 sec | Includes 2-second rate limiting delay |
| **Total pages available** | ~561 | Maximum pages on Kijiji GTA |
| **Maximum listings** | ~25,000 | 561 pages × 46 listings |
| **Cleaning time** | <5 sec | For 4,110 listings |
| **Report generation** | 10-30 sec | Depends on data size |

---

## Data Quality Notes

**What works well:**
- ✅ Title extraction (99%+ success rate)
- ✅ Price extraction (95%+ valid prices)
- ✅ Bedroom extraction (95%+ extracted)
- ✅ Location extraction (99%+ success rate)
- ✅ Listing ID extraction (100% unique)

**Known limitations:**
- ⚠️ ~20% of listings missing sqft data (imputed with mean)
- ⚠️ ~3-5% listings have "Please Contact" for price (becomes 0.0)
- ⚠️ Descriptions truncated to 200 characters
- ⚠️ Only extracts data from search results (no detailed page parsing)

---

## Future Improvements

### Planned Features:
- [ ] Store data in database (SQLite/PostgreSQL)
- [ ] Schedule automated daily scraping
- [ ] Extract additional fields (bathrooms, parking, pet-friendly)
- [ ] Price tracking over time
- [ ] ML model for price prediction
- [ ] Export to various formats (JSON, Excel, Parquet)
- [ ] Add logging for debugging
- [ ] Unit tests for data quality validation

### Integration Options:
- [ ] Integrate with RentSmart ML pipeline
- [ ] Connect to Apache Airflow for scheduling
- [ ] Deploy to cloud (AWS, GCP, Azure)

---

## Legal & Ethical Notes

**Important:**
- ✅ Scraping is for **educational and research purposes only**
- ⚠️ Always check Kijiji's `robots.txt` and Terms of Service
- ⚠️ Rate limiting (2-second delay) respects server resources
- ⚠️ Do not use scraped data for commercial purposes without permission

**Rate Limiting:**
- 2-second delay between page requests
- ~30 requests per minute maximum
- User-Agent header identifies as legitimate browser

---

## Contact & Support

- **Issues:** Check the Troubleshooting section above
- **Python Version:** 3.14.0
- **Last Updated:** December 12, 2025

---

## License

This project is provided as-is for educational purposes.

