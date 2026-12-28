import json, os, urllib.request
from pathlib import Path
from collections import Counter
from html import escape

def fetch():
    query = """query($login:String!,$cursor:String){
      user(login:$login){
        contributionsCollection {contributionCalendar {totalContributions weeks {contributionDays {weekday contributionCount}}}}
        repositories(first:100,after:$cursor,privacy:PUBLIC,isFork:false,ownerAffiliations:[OWNER]){
          pageInfo{hasNextPage endCursor} nodes{primaryLanguage{name}}
        }
      }
    }"""
    cursor=None
    langs=Counter()
    count=0
    while True:
        data=json.dumps(dict(query=query,variables=dict(login=os.environ['GITHUB_REPOSITORY_OWNER'],cursor=cursor))).encode()
        req=urllib.request.Request('https://api.github.com/graphql',data,{'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as resp:
            result=json.load(resp)
        if result.get('errors'): raise RuntimeError(result['errors'][0]['message'])
        user=result['data']['user']
        repos=user['repositories']
        count+=len(repos['nodes'])
        langs.update(n['primaryLanguage']['name'] for n in repos['nodes'] if n['primaryLanguage'])
        if not repos['pageInfo']['hasNextPage']:break
        cursor=repos['pageInfo']['endCursor']
    return user['contributionsCollection']['contributionCalendar'],count,langs

def render(calendar,count,langs):
    title=f"{calendar['totalContributions']} contributions in the last year   ·   {count} public repositories excluding forks"
    languages='Primary languages by repository   /   '+'   ·   '.join(f'{escape(k)} ({v})' for k,v in langs.most_common(3))
    s=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 260" width="1040" height="260">
    <rect width="1040" height="260" rx="20" fill="#0b1020"/>
    <text x="36" y="43" fill="#eef5ff" font-family="sans-serif" font-size="23">{title}</text>
    <text x="36" y="230" fill="#bdc9ea" font-family="sans-serif" font-size="18">{languages}</text>'''
    for i,week in enumerate(calendar['weeks']):
        for day in week['contributionDays']:
            color=['#1e2941','#24516a','#287f99','#33adc1','#51e4fc'][min(4,day['contributionCount'].bit_length())]
            s+=f'<rect x="{36+18*i}" y="{67+day["weekday"]*18}" width="14" height="14" rx="3" fill="{color}"/>'
    end=43+18*(len(calendar['weeks'])-1)
    line='M43 74'+''.join(f' H{end if j%2==0 else 43}'+(' v18' if j<6 else '') for j in range(7))
    return s+f'''<style>@media(prefers-reduced-motion:no-preference){{path{{animation:move 48s linear infinite}}}}@keyframes move{{to{{stroke-dashoffset:-1100}}}}</style>
    <path d="{line}" pathLength="1100" stroke="#be9bff" stroke-dasharray="12 1088" stroke-linecap="round" stroke-width="7" fill="none"/></svg>'''

if __name__=='__main__':
    Path('assets/activity.svg').write_text(render(*fetch()))
    p=Path('README.md')
    t=p.read_text()
    if '<!-- activity -->' in t:
        p.write_text(t.replace('<!-- activity -->','## GitHub activity\n\n<img src="./assets/activity.svg" width="100%" alt="GitHub contribution calendar and primary languages">'))
