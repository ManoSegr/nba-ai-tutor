"""Test ESPN scraper with API"""
from services.espn_scraper import ESPNInjuryScraper
from datetime import date

scraper = ESPNInjuryScraper(headless=True)
injuries = scraper.get_injury_report(date.today())

print(f'\nTotal: {len(injuries)}')
print(f'\nFirst 10 unique injuries:')
seen = set()
count = 0
for i in injuries:
    key = i['player_name'].lower()
    if key not in seen and count < 10:
        seen.add(key)
        print(f'  {i["player_name"]} ({i["team"]}) - Status: {i["injury_status"]} - {i["injury_description"][:50]}')
        count += 1

scraper.close()

