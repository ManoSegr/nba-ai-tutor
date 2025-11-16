"""Debug ESPN API response"""
import requests
import json

r = requests.get('https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/injuries')
data = r.json()

print("First team data:")
team = data['injuries'][0]
print(f"Team keys: {list(team.keys())}")
print(f"displayName: {team.get('displayName')}")
print(f"Team object: {team.get('team')}")

print("\nFirst injury:")
injury = team['injuries'][0]
print(f"Injury keys: {list(injury.keys())}")
print(f"Athlete: {injury.get('athlete', {}).get('displayName')}")

