#!/usr/bin/env python3
"""RapidAPI listing daily stats: 'App Store Top Charts JP & Global' (DaisukeNarita/app-store-top-charts-jp-global).
Sanctioned read paths: (1) provider key file /dev/shm/anicca-secrets/rapidapi-provider.key (absent as of 2026-11-03; never printed),
(2) public listing page (rapidapi.com/hub is client-rendered; server HTML carries no subscriber/call counts).
Anything not read from an original record = 'unknown (source error)'. Never estimated. Revenue only from actual payout/earnings records."""
import json, urllib.request, datetime as dt, csv, os, re
T='/workspace/team'; U='unknown (source error)'; SLUG='app-store-top-charts-jp-global'
URL=f'https://rapidapi.com/DaisukeNarita/api/{SLUG}'; KEY='/dev/shm/anicca-secrets/rapidapi-provider.key'
CSV=f'{T}/metrics/rapidapi-daily.csv'; JS=f'{T}/metrics/rapidapi-latest.json'
now=dt.datetime.now().astimezone()
row=dict(run_at=now.strftime('%Y-%m-%d %H:%M'),api=SLUG,listing_http=U,subscribers=U,calls_total=U,revenue_usd=U,source='rapidapi.com public listing page',note='')
try:
    h=urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'Mozilla/5.0'}),timeout=30)
    row['listing_http']=h.status; s=h.read().decode('utf-8','ignore')
    m=re.search(r'\\"(?:subscribersCount|subscriberCount|subscribers)\\":(\d+)',s)
    if m: row['subscribers']=int(m.group(1))
    row['note']='public page has no subscriber/call counts in server HTML' if not m else ''
except Exception as e: print('rapidapi listing error:',type(e).__name__)
if not os.path.exists(KEY): row['note']+=('; ' if row['note'] else '')+'no provider credential on box; calls and revenue need RapidAPI Provider Dashboard (Analytics / Payouts) access'
new=not os.path.exists(CSV)
with open(CSV,'a',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(row)); new and w.writeheader(); w.writerow(row)
json.dump(row,open(JS,'w'),ensure_ascii=False,indent=1)
sb=f'{T}/SCOREBOARD.md'; L=f"| RapidAPI | Reporter | 売上 {row['revenue_usd']} (実入金のみ計上) | subscribers {row['subscribers']} / calls {row['calls_total']} | 出典 RapidAPI 公開ページ {row['run_at']} JST | → | Provider Dashboard の Analytics/Payouts を読める認証が要る |"
try:
    t=open(sb,encoding='utf-8').read().split('\n'); i=[k for k,x in enumerate(t) if x.startswith('| RapidAPI | Reporter')]
    if i: t[i[0]]=L
    else:
        j=max(k for k,x in enumerate(t) if x.startswith('| Apify Store') or x.startswith('| 9 Capafy')); t.insert(j+1,L)
    open(sb,'w',encoding='utf-8').write('\n'.join(t))
except Exception as e: print('scoreboard error:',type(e).__name__)
print(json.dumps(row,ensure_ascii=False))
