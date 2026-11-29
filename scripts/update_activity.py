#!/usr/bin/env python3
"""Refresh the profile activity panel from GitHub's GraphQL API."""
import datetime as dt
import json
import os
from pathlib import Path
import urllib.request
import xml.sax.saxutils as xml

USERNAME = 'rh-soboh'
NOW = dt.datetime.now(dt.timezone.utc)
START = NOW - dt.timedelta(days=364)
QUERY = '''query($login:String!, $from:DateTime!, $to:DateTime!, $prs:String!) {
  user(login:$login) {
    followers { totalCount }
    repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false) { totalCount }
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
  search(query:$prs, type:ISSUE, first:1) { issueCount }
}'''
token = os.environ.get('GH_TOKEN')
if not token:
    raise SystemExit('GH_TOKEN is required')
variables = {'login': USERNAME, 'from': START.strftime('%Y-%m-%dT00:00:00Z'),
             'to': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'),
             'prs': f'author:{USERNAME} is:pr is:public'}
request = urllib.request.Request('https://api.github.com/graphql',
    data=json.dumps({'query': QUERY, 'variables': variables}).encode(),
    headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
             'User-Agent': 'rh-soboh-profile'}, method='POST')
with urllib.request.urlopen(request, timeout=30) as response:
    payload = json.load(response)
if payload.get('errors') or not payload.get('data', {}).get('user'):
    raise SystemExit('GitHub GraphQL error: ' + json.dumps(payload.get('errors')))
data = payload['data']
user = data['user']
calendar = user['contributionsCollection']['contributionCalendar']
weeks = calendar['weeks'][-54:]
colors = {'NONE':'#202b2b', 'FIRST_QUARTILE':'#285b4a', 'SECOND_QUARTILE':'#33866a',
          'THIRD_QUARTILE':'#62b88f', 'FOURTH_QUARTILE':'#b5efb1'}
rects=[]
for col, week in enumerate(weeks):
    for day in week['contributionDays']:
        weekday=(dt.date.fromisoformat(day['date']).weekday()+1)%7
        x=78+col*19
        y=214+weekday*18
        tooltip=xml.escape(f"{day['date']}: {day['contributionCount']} contributions")
        rects.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{colors[day["contributionLevel"]]}"><title>{tooltip}</title></rect>')
stat_values=[('CONTRIBUTIONS / 12 MONTHS',calendar['totalContributions']),
             ('PUBLIC REPOSITORIES',user['repositories']['totalCount']),
             ('PUBLIC PULL REQUESTS',data['search']['issueCount']),
             ('FOLLOWERS',user['followers']['totalCount'])]
stat_markup=[]
for i,(label,value) in enumerate(stat_values):
    x=42+i*285
    if i: stat_markup.append(f'<path d="M{x-17} 57v95" stroke="#2d3d3c"/>')
    stat_markup.append(f'<text x="{x}" y="83" fill="#a1b1a6" font-family="monospace" font-size="11" letter-spacing="1">{xml.escape(label)}</text>')
    stat_markup.append(f'<text x="{x}" y="133" fill="#e4f4e7" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="40">{value:,}</text>')
updated=NOW.strftime('%d %b %Y · %H:%M UTC')
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="420" viewBox="0 0 1200 420" role="img" aria-label="GitHub activity: {calendar['totalContributions']} contributions in the past 12 months, {user['repositories']['totalCount']} public repositories, {data['search']['issueCount']} public pull requests, and {user['followers']['totalCount']} followers.">
<rect width="1200" height="420" rx="12" fill="#101918"/><rect x=".5" y=".5" width="1199" height="419" rx="12" fill="none" stroke="#344640"/>
<rect x="0" y="0" width="1200" height="36" rx="12" fill="#1a2824"/><rect x="0" y="24" width="1200" height="12" fill="#1a2824"/>
<text x="21" y="24" fill="#a5d9b5" font-family="monospace" font-size="12" letter-spacing="1">ACTIVITY / GITHUB</text><text x="1176" y="24" text-anchor="end" fill="#829a89" font-family="monospace" font-size="11">UPDATED {xml.escape(updated)}</text>
{''.join(stat_markup)}<path d="M24 165H1176" stroke="#2d3d3c"/>
<text x="41" y="194" fill="#c5d9c9" font-family="monospace" font-size="12" letter-spacing="1">CONTRIBUTION ACTIVITY</text><text x="1157" y="194" text-anchor="end" fill="#8b9e8f" font-family="monospace" font-size="11">ROLLING 12 MONTHS · UTC</text>
<text x="40" y="246" fill="#84998b" font-family="monospace" font-size="10">M</text><text x="40" y="282" fill="#84998b" font-family="monospace" font-size="10">W</text><text x="40" y="318" fill="#84998b" font-family="monospace" font-size="10">F</text>
{''.join(rects)}
<text x="43" y="378" fill="#899e90" font-family="monospace" font-size="11">SOURCE: GITHUB GRAPHQL · REFRESHES DAILY</text>
<text x="986" y="378" fill="#899e90" font-family="monospace" font-size="11">LESS</text><rect x="1025" y="366" width="13" height="13" rx="3" fill="#202b2b"/><rect x="1043" y="366" width="13" height="13" rx="3" fill="#285b4a"/><rect x="1061" y="366" width="13" height="13" rx="3" fill="#33866a"/><rect x="1079" y="366" width="13" height="13" rx="3" fill="#62b88f"/><rect x="1097" y="366" width="13" height="13" rx="3" fill="#b5efb1"/><text x="1122" y="378" fill="#899e90" font-family="monospace" font-size="11">MORE</text>
</svg>'''
Path('assets/activity.svg').write_text(svg, encoding='utf-8')
