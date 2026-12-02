#!/usr/bin/env python3
"""Apify actor daily stats (S7JAoTNiztat9Qwuq). Token read from /dev/shm/anicca-secrets/anicca-apify.token, never printed.
Fields: GET /v2/acts/{id} data.stats.totalUsers/totalUsers7Days/totalUsers30Days/totalRuns/lastRunStartedAt, data.pricingInfos[-1].pricingModel/startedAt;
GET /v2/acts/{id}/runs?desc=1 (runs visible to owner token, counted in last 24h).
Revenue: Apify API has no public creator-earnings endpoint -> 'unknown (source error)'. Never estimated. PPE pricing effective 2026-11-16."""
import json, urllib.request, datetime as dt, csv, os, re
ACT='S7JAoTNiztat9Qwuq'; T='/workspace/team'; U='unknown (source error)'
CSV=f'{T}/metrics/apify-daily.csv'; JS=f'{T}/metrics/apify-latest.json'
def g(p):
    tok=open('/dev/shm/anicca-secrets/anicca-apify.token').read().strip()
    r=urllib.request.Request('https://api.apify.com/v2'+p,headers={'Authorization':'Bearer '+tok})
    return json.load(urllib.request.urlopen(r,timeout=30))['data']
now=dt.datetime.now().astimezone()
row=dict(run_at=now.strftime('%Y-%m-%d %H:%M'),actor=ACT,users_total=U,users_7d=U,users_30d=U,runs_total=U,runs_24h_owner_visible=U,last_run_jst=U,pricing_model=U,pricing_started_at_api=U,revenue_usd=U,source='api.apify.com/v2/acts')
try:
    a=g(f'/acts/{ACT}'); s=a['stats']
    row.update(users_total=s['totalUsers'],users_7d=s['totalUsers7Days'],users_30d=s['totalUsers30Days'],runs_total=s['totalRuns'])
    if s.get('lastRunStartedAt'): row['last_run_jst']=dt.datetime.fromisoformat(s['lastRunStartedAt'].replace('Z','+00:00')).astimezone().strftime('%Y-%m-%d %H:%M')
    pi=(a.get('pricingInfos') or [{}])[-1]; row['pricing_model']=pi.get('pricingModel',U)
    if pi.get('startedAt'): row['pricing_started_at_api']=pi['startedAt'][:10]
except Exception as e: print('apify act error:',type(e).__name__)
try:
    cut=dt.datetime.now(dt.timezone.utc)-dt.timedelta(hours=24); n=0
    for it in g(f'/acts/{ACT}/runs?desc=1&limit=1000')['items']:
        if dt.datetime.fromisoformat(it['startedAt'].replace('Z','+00:00'))>=cut: n+=1
    row['runs_24h_owner_visible']=n
except Exception as e: print('apify runs error:',type(e).__name__)
new=not os.path.exists(CSV)
with open(CSV,'a',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(row)); new and w.writeheader(); w.writerow(row)
json.dump(row,open(JS,'w'),ensure_ascii=False,indent=1)
# scoreboard row (one line, replaced each run)
sb=f'{T}/SCOREBOARD.md'; L=f"| Apify Store | Reporter | 売上 {row['revenue_usd']} (収益APIなし・確定売上に含めず; PPE 設定 {row['pricing_started_at_api']}・課金適用 2026-11-16) | users {row['users_total']} (7d {row['users_7d']}/30d {row['users_30d']}) / runs {row['runs_total']} (24h {row['runs_24h_owner_visible']}) | 出典 Apify API {row['run_at']} JST | → | 11/16 以降 Apify Console の payout を実読 |"
try:
    t=open(sb,encoding='utf-8').read().split('\n'); i=[k for k,x in enumerate(t) if x.startswith('| Apify Store | Reporter')]
    if i: t[i[0]]=L
    else:
        j=max(k for k,x in enumerate(t) if x.startswith('| 9 Capafy') or x.startswith('| Apify Store')); t.insert(j+1,L)
    open(sb,'w',encoding='utf-8').write('\n'.join(t))
except Exception as e: print('scoreboard error:',type(e).__name__)
print(json.dumps(row,ensure_ascii=False))
