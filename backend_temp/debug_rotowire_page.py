"""
Debug Rotowire Page Structure
------------------------------
Save page HTML to file for inspection
"""

from services.rotowire_scraper import RotowireScraper
from datetime import date
from pathlib import Path


def main():
    print("=" * 70)
    print("ROTOWIRE PAGE DEBUG")
    print("=" * 70)
    print()
    
    scraper = RotowireScraper(
        cookies_file=r"C:\Users\Manos\nba-ai-tutor\rotowire_cookies.json",
        headless=False
    )
    
    # Login
    if not scraper._login():
        print("[ERROR] Login failed")
        return
    
    # Get today's page
    today = date.today()
    url = f"{scraper.INJURY_URL}?date={today.strftime('%Y-%m-%d')}"
    
    print(f"[DEBUG] Navigating to: {url}")
    scraper._init_driver()
    scraper.driver.get(url)
    
    # Wait for page
    import time
    time.sleep(5)
    
    # Save page source
    output_file = Path("rotowire_page_debug.html")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(scraper.driver.page_source)
    
    print(f"[OK] Page saved to: {output_file}")
    print(f"[INFO] Page length: {len(scraper.driver.page_source)} characters")
    
    # Check for key elements
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(scraper.driver.page_source, 'html.parser')
    
    print(f"\n[DEBUG] Page analysis:")
    print(f"  - Title: {soup.title.string if soup.title else 'N/A'}")
    print(f"  - Tables found: {len(soup.find_all('table'))}")
    print(f"  - Contains 'subscribe': {'subscribe' in scraper.driver.page_source.lower()}")
    print(f"  - Contains 'loading': {'loading' in scraper.driver.page_source.lower()}")
    print(f"  - Contains 'injury': {'injury' in scraper.driver.page_source.lower()}")
    
    # Try to find any data
    tables = soup.find_all('table')
    for i, table in enumerate(tables[:3], 1):
        rows = table.find_all('tr')
        print(f"  - Table {i}: {len(rows)} rows")
        if rows:
            print(f"    First row: {rows[0].get_text(strip=True)[:100]}")
    
    scraper.close()
    print("\n[COMPLETE] Debug complete!")


if __name__ == "__main__":
    main()

