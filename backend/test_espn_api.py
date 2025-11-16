"""Quick test of ESPN API endpoint"""
import requests

url = "https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
r = requests.get(url, timeout=5)
print(f'Status: {r.status_code}')
print(f'Content-Type: {r.headers.get("Content-Type")}')
print(f'Response length: {len(r.text)}')
if r.status_code == 200:
    try:
        data = r.json()
        print(f'JSON keys: {list(data.keys()) if isinstance(data, dict) else "Not a dict"}')
        print(f'First 1000 chars: {r.text[:1000]}')
    except:
        print(f'First 1000 chars: {r.text[:1000]}')

