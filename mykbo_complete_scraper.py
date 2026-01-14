#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MyKBO Stats Complete Scraper
Extracts all batting statistics and saves to timestamped directories.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
import pandas as pd
from datetime import datetime
import os
import time
import sys


class MyKBOCompleteScraper:
    """Complete scraper for MyKBO Stats data"""
    
    def __init__(self, year=2025, headless=True, verbose=False):
        self.base_url = "https://mykbostats.com"
        self.year = year
        self.driver = None
        self.headless = headless
        self.verbose = verbose
        self.output_base_dir = 'output'
        self.current_run_dir = None
        self.create_run_directory()
    
    def create_run_directory(self):
        """Create new directory for each run"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.current_run_dir = os.path.join(self.output_base_dir, f'mykbo_{timestamp}')
        os.makedirs(self.current_run_dir, exist_ok=True)
    
    def init_driver(self):
        """Initialize Selenium WebDriver"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--log-level=3')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        try:
            service = Service(log_path=os.devnull)
            self.driver = webdriver.Chrome(options=chrome_options, service=service)
            self.driver.implicitly_wait(10)
            return True
        except Exception as e:
            print(f"Failed to initialize driver: {e}")
            return False
    
    def get_table_data(self, url, wait_time=10):
        """Extract table data from URL with retry logic"""
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                self.driver.execute_script(f"window.open('{url}', '_blank');")
                self.driver.switch_to.window(self.driver.window_handles[-1])
                
                wait = WebDriverWait(self.driver, wait_time)
                wait.until(EC.presence_of_element_located((By.TAG_NAME, 'table')))
                
                time.sleep(3)
                
                tables = self.driver.find_elements(By.TAG_NAME, 'table')
                
                all_data = []
                for table in tables:
                    try:
                        headers = []
                        try:
                            header_row = table.find_element(By.TAG_NAME, 'thead')
                            ths = header_row.find_elements(By.TAG_NAME, 'th')
                            headers = [th.text.strip() for th in ths if th.text.strip()]
                        except:
                            rows = table.find_elements(By.TAG_NAME, 'tr')
                            if rows:
                                ths = rows[0].find_elements(By.TAG_NAME, 'th')
                                headers = [th.text.strip() for th in ths if th.text.strip()]
                        
                        if not headers:
                            continue
                        
                        try:
                            tbody = table.find_element(By.TAG_NAME, 'tbody')
                            rows = tbody.find_elements(By.TAG_NAME, 'tr')
                        except:
                            rows = table.find_elements(By.TAG_NAME, 'tr')[1:]
                        
                        for row in rows:
                            cols = row.find_elements(By.TAG_NAME, 'td')
                            if len(cols) > 0:
                                row_data = {}
                                for i, col in enumerate(cols):
                                    if i < len(headers):
                                        row_data[headers[i]] = col.text.strip()
                                if row_data:
                                    all_data.append(row_data)
                    except Exception as e:
                        continue
                
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
                
                return all_data
                
            except Exception as e:
                try:
                    if len(self.driver.window_handles) > 1:
                        self.driver.close()
                        self.driver.switch_to.window(self.driver.window_handles[0])
                except:
                    pass
                
                if attempt < max_retries - 1:
                    time.sleep(2)
                    try:
                        self.driver.quit()
                        self.init_driver()
                    except:
                        pass
        
        return []
    
    def get_stat_data(self, category, stat_type, stat_name):
        """Extract statistics data"""
        url = f"{self.base_url}/stats/top/{stat_type}/{self.year}"
        data = self.get_table_data(url)
        
        if data:
            df = pd.DataFrame(data)
            return df
        else:
            return pd.DataFrame()
    
    def clean_player_name(self, name):
        """Remove rank numbers and clean player name"""
        import re
        if pd.isna(name):
            return name
        # Remove leading numbers and dots (e.g., "1. 선수명" -> "선수명")
        cleaned = re.sub(r'^\d+\.?\s*', '', str(name))
        # Remove any trailing numbers or special characters
        cleaned = re.sub(r'\s+\d+$', '', cleaned)
        return cleaned.strip()
    
    def merge_batting_stats(self, stat_dfs):
        """Merge multiple batting stats into single dataframe"""
        if not stat_dfs:
            return pd.DataFrame()
        
        # BA must exist for filtering
        if 'BA' not in stat_dfs or stat_dfs['BA'].empty:
            print("  Warning: BA data not found, cannot filter players")
            return pd.DataFrame()
        
        # Start with the first dataframe
        merged_df = None
        player_col = None
        
        # Find the player name column
        for df in stat_dfs.values():
            if not df.empty:
                for col in df.columns:
                    if any(keyword in col.lower() for keyword in ['name', '선수', 'player', '이름']):
                        player_col = col
                        break
                if player_col:
                    break
        
        if not player_col:
            # If no player column found, use first column
            player_col = stat_dfs[list(stat_dfs.keys())[0]].columns[0] if stat_dfs else None
        
        for stat_name, df in stat_dfs.items():
            if df.empty:
                continue
            
            # Clean player names first
            df = df.copy()
            df[player_col] = df[player_col].apply(self.clean_player_name)
            
            # Select only player name and the main stat column
            stat_col = None
            for col in df.columns:
                if col != player_col and col not in ['Team', '팀', 'Rank', '순위', '#']:
                    stat_col = col
                    break
            
            if stat_col:
                # Create a clean dataframe with player and stat
                temp_df = df[[player_col, stat_col]].copy()
                temp_df.columns = [player_col, stat_name]
                
                if merged_df is None:
                    merged_df = temp_df
                else:
                    merged_df = merged_df.merge(temp_df, on=player_col, how='outer')
        
        # Filter: Only keep players with BA data (규정타석)
        if merged_df is not None and 'BA' in merged_df.columns:
            merged_df = merged_df.dropna(subset=['BA'])
            print(f"  Filtered to {len(merged_df)} players with BA data (규정타석)")
        
        return merged_df if merged_df is not None else pd.DataFrame()
    
    def close(self):
        """Close browser"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
    
    def save_to_excel(self, dataframes, filename=None):
        """Save all data to single Excel file with multiple sheets"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = os.path.join(self.current_run_dir, f'MyKBO_{self.year}_complete_{timestamp}.xlsx')
        
        valid_dfs = {name: df for name, df in dataframes.items() if not df.empty}
        
        if valid_dfs:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                for sheet_name, df in valid_dfs.items():
                    safe_sheet_name = sheet_name.replace('/', '_').replace('\\', '_')[:31]
                    df.to_excel(writer, sheet_name=safe_sheet_name, index=False)
            return filename
        else:
            return None


def collect_year_data(scraper, year):
    """Collect data for a specific year"""
    print(f"\n[{year}] Pulling data...")
    
    scraper.year = year
    
    try:
        batting_stats = [
            ('ba', 'BA'),
            ('ops', 'OPS'),
            ('hr', 'HR'),
            ('rbi', 'RBI'),
            ('war', 'WAR'),
        ]
        
        stat_dfs = {}
        
        for stat_code, stat_name in batting_stats:
            try:
                print(f"  Fetching {stat_name}...")
                df = scraper.get_stat_data('Batting', stat_code, stat_name)
                if not df.empty:
                    stat_dfs[stat_name] = df
                time.sleep(2)
            except Exception as e:
                print(f"  Failed to fetch {stat_name}: {e}")
                continue
        
        if stat_dfs:
            # Merge all stats into one dataframe
            merged_df = scraper.merge_batting_stats(stat_dfs)
            
            if not merged_df.empty:
                dataframes = {str(year): merged_df}
                
                print(f"[{year}] Successfully merged {len(stat_dfs)} stats with {len(merged_df)} players")
                
                return dataframes
            else:
                print(f"[{year}] Failed to merge data")
                return None
        else:
            print(f"[{year}] No data collected")
            return None
    
    except Exception as e:
        print(f"[{year}] Error: {e}")
        return None


def main():
    """Main execution function"""
    print("=" * 80)
    print("KBO Stats Scraper - 2020-2025 Data")
    print("=" * 80)
    
    years = [2020, 2021, 2022, 2023, 2024, 2025]
    
    scraper = MyKBOCompleteScraper(year=years[0], headless=True, verbose=False)
    
    if not scraper.init_driver():
        print("Failed to initialize driver")
        return
    
    try:
        all_dataframes = {}
        
        for year in years:
            year_data = collect_year_data(scraper, year)
            if year_data:
                all_dataframes.update(year_data)
        
        # Save all years to single Excel file
        if all_dataframes:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = os.path.join(scraper.current_run_dir, f'MyKBO_Batting_Stats_{timestamp}.xlsx')
            excel_file = scraper.save_to_excel(all_dataframes, filename)
            
            print("\n" + "=" * 80)
            print("Data collection completed")
            print("=" * 80)
            print(f"\nSaved: {os.path.basename(filename)}")
            print(f"Location: {scraper.current_run_dir}/")
            print(f"Sheets: {list(all_dataframes.keys())}")
        else:
            print("\nNo data collected")
    
    finally:
        scraper.close()


if __name__ == "__main__":
    main()
