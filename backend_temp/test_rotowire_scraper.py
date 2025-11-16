"""
Test Rotowire Scraper
---------------------
Quick test to verify Rotowire scraper works before running full collection.
"""

import os
from datetime import date
from pathlib import Path
from services.rotowire_scraper import RotowireScraper, RotowireInjuryDatabase


def main():
    print("=" * 70)
    print("ROTOWIRE SCRAPER TEST")
    print("=" * 70)
    print()
    
    # Check for cookies file first
    cookies_file = r"C:\Users\Manos\nba-ai-tutor\rotowire_cookies.json"
    has_cookies = Path(cookies_file).exists()
    
    # Check credentials (optional if cookies exist)
    username = os.getenv('ROTOWIRE_USERNAME')
    password = os.getenv('ROTOWIRE_PASSWORD')
    
    if has_cookies:
        print(f"[OK] Cookies file found: {cookies_file}")
        print("[INFO] Will use cookies for authentication")
    elif username and password:
        print(f"[OK] Credentials found for user: {username}")
        print("[INFO] Will use login credentials")
    else:
        print("[ERROR] Need either cookies file or credentials")
        print(f"Cookies file: {cookies_file}")
        print("OR set credentials:")
        print("  set ROTOWIRE_USERNAME=your_username")
        print("  set ROTOWIRE_PASSWORD=your_password")
        return
    
    print()
    
    # Initialize scraper
    print("[INIT] Initializing scraper...")
    scraper = RotowireScraper(
        cookies_file=cookies_file,
        headless=False  # Show browser for testing
    )
    
    # Test login
    print("[TEST] Testing login...")
    if scraper._login():
        print("[OK] Login successful!")
    else:
        print("[ERROR] Login failed - check credentials")
        scraper.close()
        return
    
    print()
    
    # Test getting today's injury report
    print("[TEST] Getting today's injury report...")
    today = date.today()
    
    # Clear cache for testing
    cache_file = Path("data/rotowire_cache") / f"injuries_{today.isoformat()}.json"
    if cache_file.exists():
        cache_file.unlink()
        print(f"[DEBUG] Cleared cache file for testing")
    
    injuries = scraper.get_injury_report(today)
    
    print(f"[OK] Found {len(injuries)} injuries for {today}")
    
    if injuries:
        print("\nSample injuries:")
        for i, injury in enumerate(injuries[:5], 1):
            print(f"  {i}. {injury['player_name']} ({injury['team']}) - Status: {injury['injury_status']}")
    else:
        print("\n[INFO] No injuries found. This could mean:")
        print("  - No injuries for today")
        print("  - API endpoint needs different parameters")
        print("  - Response format is different than expected")
        print("\n[DEBUG] Check data/rotowire_cache/api_response_*.html for API response")
    
    print()
    print("=" * 70)
    print("[COMPLETE] Scraper test successful!")
    print("=" * 70)
    
    # Cleanup
    scraper.close()


if __name__ == "__main__":
    main()

