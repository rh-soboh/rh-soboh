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
colors = {'NONE':'#222d4b', 'FIRST_QUARTILE':'#185c77', 'SECOND_QUARTILE':'#238eaa',
          'THIRD_QUARTILE':'#55c9d2', 'FOURTH_QUARTILE':'#fed081'}
stat_values=[('CONTRIBUTIONS / 12 MONTHS',calendar['totalContributions'],'#66e8f1'),
             ('PUBLIC REPOSITORIES',user['repositories']['totalCount'],'#80e7be'),
             ('PUBLIC PULL REQUESTS',data['search']['issueCount'],'#ffbd76'),
             ('FOLLOWERS',user['followers']['totalCount'],'#f194df')]
stat_markup=[]
for i,(label,value,accent) in enumerate(stat_values):
    x=24+i*215
    stat_markup.append(f'<rect x="{x}" y="45" width="200" height="103" rx="4" fill="#15223d" stroke="#354c6e"/>')
    stat_markup.append(f'<rect x="{x}" y="45" width="200" height="3" fill="{accent}"/>')
    stat_markup.append(f'<text x="{x+12}" y="74" fill="#a5b7d3" font-family="monospace" font-size="9">{xml.escape(label)}</text>')
    stat_markup.append(f'<text x="{x+12}" y="124" fill="{accent}" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="38">{value:,}</text>')
updated=NOW.strftime('%d %b %Y · %H:%M UTC')
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="169" viewBox="0 0 880 169" role="img" aria-label="GitHub activity: {calendar['totalContributions']} contributions in the past 12 months, {user['repositories']['totalCount']} public repositories, {data['search']['issueCount']} public pull requests, and {user['followers']['totalCount']} followers.">
<rect width="880" height="169" fill="#0b1126"/><path d="M0 0H880" stroke="#314663"/><text x="25" y="28" fill="#edf3ff" font-family="Arial,Helvetica,sans-serif" font-size="18" font-weight="700">GITHUB ACTIVITY</text><text x="221" y="27" fill="#64e5f1" font-family="monospace" font-size="10">/ LIVE DATA</text><text x="855" y="27" text-anchor="end" fill="#879ab9" font-family="monospace" font-size="9">UPDATED {xml.escape(updated)}</text>{''.join(stat_markup)}</svg>'''
Path('assets/activity.svg').write_text(svg, encoding='utf-8')

# Each isometric block is one real day. Height is a capped scale of that day's count.
blocks=[]
for col,week in enumerate(weeks):
    for day in week['contributionDays']:
        row=(dt.date.fromisoformat(day['date']).weekday()+1)%7
        count=day['contributionCount']
        h=min(58,2+count*4) if count else 2
        x=63+col*13+row*5
        y=90+col*1.5+row*5
        color=colors[day['contributionLevel']]
        tip=xml.escape(f"{day['date']}: {count} contributions")
        # The left and right faces remain dark enough to give the skyline depth.
        blocks.append((col+row,f'<g><title>{tip}</title><path d="M{x} {y-h}l5 2v{h}l-5-2z" fill="#1b536d"/><path d="M{x+5} {y-h+2}l6-3v{h}l-6 3z" fill="#263c64"/><path d="M{x} {y-h}l6-3 5 2-6 3z" fill="{color}"/></g>'))
city=''.join(s for _,s in sorted(blocks,key=lambda item:item[0]))
city_svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="290" viewBox="0 0 880 290" role="img" aria-label="Contribution city: an isometric block for each day of GitHub activity in the past 12 months. Taller blocks indicate more contributions; height is capped.">
<rect width="880" height="290" fill="#0d152d"/><path d="M0 0H880" stroke="#293f5d"/><text x="25" y="30" fill="#edf3ff" font-family="Arial,Helvetica,sans-serif" font-size="18" font-weight="700">CONTRIBUTION CITY</text><text x="255" y="29" fill="#f1a1df" font-family="monospace" font-size="10">/ ONE BLOCK PER DAY</text><text x="855" y="29" text-anchor="end" fill="#879ab9" font-family="monospace" font-size="9">LAST 12 MONTHS</text>
<path d="M56 103l690 80 42 35-690-80z" fill="#131e39" stroke="#293f5d"/><path d="M60 109l690 80M79 121l690 80M97 133l690 80" stroke="#263b59"/>{city}
<path d="M25 259H855" stroke="#2e415d"/><text x="25" y="279" fill="#8ea2c1" font-family="monospace" font-size="9">EACH BLOCK = ONE DAY · HEIGHT SCALED AND CAPPED</text><text x="704" y="279" fill="#8ea2c1" font-family="monospace" font-size="9">LESS</text><rect x="738" y="270" width="9" height="9" fill="#222d4b"/><rect x="751" y="270" width="9" height="9" fill="#185c77"/><rect x="764" y="270" width="9" height="9" fill="#238eaa"/><rect x="777" y="270" width="9" height="9" fill="#55c9d2"/><rect x="790" y="270" width="9" height="9" fill="#fed081"/><text x="809" y="279" fill="#8ea2c1" font-family="monospace" font-size="9">MORE</text></svg>'''
Path('assets/city.svg').write_text(city_svg, encoding='utf-8')
