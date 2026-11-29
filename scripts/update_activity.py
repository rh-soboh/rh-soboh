#!/usr/bin/env python3
"""Generate a compact activity graphic from GitHub's GraphQL API."""
import datetime as dt
import json
import os
from pathlib import Path
import urllib.request
import xml.sax.saxutils as xml

USERNAME = 'rh-soboh'
now = dt.datetime.now(dt.timezone.utc)
start = now - dt.timedelta(days=364)
query = '''query($login:String!, $from:DateTime!, $to:DateTime!, $prs:String!) {
  user(login:$login) {
    repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false) { totalCount }
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
  }
  search(query:$prs, type:ISSUE, first:1) { issueCount }
}'''
token = os.environ.get('GH_TOKEN')
if not token:
    raise SystemExit('GH_TOKEN is required')
variables = {
    'login': USERNAME,
    'from': start.strftime('%Y-%m-%dT00:00:00Z'),
    'to': now.strftime('%Y-%m-%dT%H:%M:%SZ'),
    'prs': f'author:{USERNAME} is:pr is:public',
}
request = urllib.request.Request(
    'https://api.github.com/graphql',
    data=json.dumps({'query': query, 'variables': variables}).encode(),
    headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
             'User-Agent': 'rh-soboh-profile'},
    method='POST',
)
with urllib.request.urlopen(request, timeout=30) as response:
    payload = json.load(response)
if payload.get('errors') or not payload.get('data', {}).get('user'):
    raise SystemExit('GitHub GraphQL error: ' + json.dumps(payload.get('errors')))
data = payload['data']
user = data['user']
calendar = user['contributionsCollection']['contributionCalendar']
weeks = [sum(day['contributionCount'] for day in week['contributionDays'])
         for week in calendar['weeks']]
peak = max(weeks, default=0) or 1
bars = []
for i, count in enumerate(weeks):
    height = max(2, round(50 * count / peak))
    x = 31 + i * 19
    bars.append(f'<rect x="{x}" y="{102-height}" width="9" height="{height}" rx="2" fill="#ad9ae7" opacity="{0.25 if count == 0 else 0.85}"/>')
updated = xml.escape(now.strftime('%d %b %Y'))
total = calendar['totalContributions']
repos = user['repositories']['totalCount']
prs = data['search']['issueCount']
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="145" viewBox="0 0 1100 145" role="img" aria-label="Weekly GitHub contributions over the past 365 days, from oldest to newest.">
<rect width="1100" height="145" rx="8" fill="#171720"/><rect x=".5" y=".5" width="1099" height="144" rx="7.5" fill="none" stroke="#343440"/>
<text x="30" y="32" fill="#b5a7e4" font-family="monospace" font-size="11" letter-spacing="1.4">ACTIVITY TRACE / WEEKLY CONTRIBUTIONS</text><text x="1070" y="32" text-anchor="end" fill="#8e8d9e" font-family="monospace" font-size="10">UPDATED {updated} UTC</text>
<path d="M30 103H1070" stroke="#393845"/>{''.join(bars)}
<text x="30" y="126" fill="#8e8d9e" font-family="monospace" font-size="10">365 DAYS AGO</text><text x="1070" y="126" text-anchor="end" fill="#8e8d9e" font-family="monospace" font-size="10">NOW</text>
</svg>'''
Path('assets/activity.svg').write_text(svg, encoding='utf-8')
readme = Path('README.md')
content = readme.read_text(encoding='utf-8')
start_marker = '<!-- activity:start -->'
end_marker = '<!-- activity:end -->'
if content.count(start_marker) != 1 or content.count(end_marker) != 1:
    raise SystemExit('README must contain exactly one pair of activity markers')
start_index = content.index(start_marker) + len(start_marker)
end_index = content.index(end_marker)
if end_index < start_index:
    raise SystemExit('README activity markers are out of order')
metrics = (f"\n**{total:,}** contributions in the past 365 days · "
           f"**{prs:,}** public pull requests · **{repos:,}** public non-fork repositories\n")
readme.write_text(content[:start_index] + metrics + content[end_index:], encoding='utf-8')
