# KBO Stats Scraper

Python script for scraping Korean Baseball Organization (KBO) statistics from MyKBO Stats.

## Features

- Extract batting and pitching statistics for multiple years
- Save data in Excel format with multiple sheets
- Automatic timestamped output directories
- Simplified logging output

## Requirements

```bash
pip install -r requirements.txt
```

Main dependencies:
- selenium
- pandas
- openpyxl

## Usage

```bash
python3 mykbo_complete_scraper.py
```

The script will automatically collect data for 2024 and 2025 seasons.

## Output Structure

```
output/
└── mykbo_YYYYMMDD_HHMMSS/
    ├── MyKBO_2024_complete_YYYYMMDD_HHMMSS.xlsx
    └── MyKBO_2025_complete_YYYYMMDD_HHMMSS.xlsx
```

Each Excel file contains multiple sheets with different statistics.

## Chrome WebDriver

Install ChromeDriver:

```bash
brew install chromedriver
```

## Data Collected

### Batting Statistics
- Batting Average (BA)
- On-base Plus Slugging (OPS)
- Home Runs (HR)
- Runs Batted In (RBI)
- Stolen Bases (SB)
- Runs (R)
- Hits (H)
- Doubles (2B)
- Triples (3B)

### Pitching Statistics
- Earned Run Average (ERA)
- Wins (W)
- Saves (SV)
- Strikeouts (K)
- WHIP
- Innings Pitched (IP)
- Quality Starts (QS)
- Holds (HLD)

## Notes

- Each run creates a new timestamped directory
- Data collection includes automatic retry logic
- Browser runs in headless mode by default

## License

For educational and personal use only.
