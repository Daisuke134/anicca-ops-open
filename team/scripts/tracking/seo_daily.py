#!/usr/bin/env python3
"""GSC per-day clicks/impressions/CTR/position for https://aniccaai.com/ (last 28d) + top pages (28d).
Creds /dev/shm/anicca-secrets/gsc-adc.json (same as marketing/seo/gsc.py). Upserts metrics/seo-daily.csv."""
import json,urllib.request,urllib.parse,datetime,sys
sys.path.insert(0,"/workspace/team/scripts/tracking"); from common import *
SITE="https://aniccaai.com/"; t=now(); F=["date","kind","page","clicks","impressions","ctr","position","read_at","source"]
src="Google Search Console searchAnalytics sc property https://aniccaai.com/"
e=datetime.date.today()-datetime.timedelta(days=2); s=e-datetime.timedelta(days=27); rows=[]
try:
    d=json.load(open(f"{S}/gsc-adc.json"))
    tok=json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token",urllib.parse.urlencode({"client_id":d["client_id"],"client_secret":d["client_secret"],"refresh_token":d["refresh_token"],"grant_type":"refresh_token"}).encode()))["access_token"]
    H={"Authorization":"Bearer "+tok,"x-goog-user-project":d["quota_project_id"],"Content-Type":"application/json"}
    def q(dims):
        u=f"https://www.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(SITE,safe='')}/searchAnalytics/query"
        return json.load(urllib.request.urlopen(urllib.request.Request(u,json.dumps({"startDate":str(s),"endDate":str(e),"dimensions":dims,"rowLimit":25}).encode(),H,method="POST"))).get("rows",[])
    seen=set()
    for r in q(["date"]):
        seen.add(r["keys"][0]); rows.append(dict(date=r["keys"][0],kind="day",page="",clicks=r["clicks"],impressions=r["impressions"],ctr=round(r["ctr"],4),position=round(r["position"],2),read_at=t,source=src))
    i=s
    while i<=e:   # GSC omits days with zero impressions -> those are real zeros per GSC, mark explicitly
        if str(i) not in seen: rows.append(dict(date=str(i),kind="day",page="",clicks=0,impressions=0,ctr="",position="",read_at=t,source=src+" (no row returned = 0 impressions)"))
        i+=datetime.timedelta(days=1)
    for r in q(["page"])[:10]:
        rows.append(dict(date=f"{s}..{e}",kind="top_page_28d",page=r["keys"][0],clicks=r["clicks"],impressions=r["impressions"],ctr=round(r["ctr"],4),position=round(r["position"],2),read_at=t,source=src))
except Exception as x:
    rows.append(dict(date=str(e),kind="day",clicks=err(x),impressions=err(x),ctr=err(x),position=err(x),read_at=t,source=src))
n=upsert(f"{M}/seo-daily.csv",F,rows,["date","kind","page"])
days=sorted([r for r in rows if r["kind"]=="day" and isinstance(r["clicks"],(int,float))],key=lambda r:r["date"])
def tot(L): return dict(clicks=sum(r["clicks"] for r in L),impressions=sum(r["impressions"] for r in L))
summary("seo",{"read_at":t,"range":f"{s}..{e}","last7":tot(days[-7:]),"prev7":tot(days[-14:-7]),"days":[{k:r[k] for k in("date","clicks","impressions","position")} for r in days],"top_pages":[{k:r[k] for k in("page","clicks","impressions","position")} for r in rows if r["kind"]=="top_page_28d"][:5],"source":src} if days else {"error":rows[0]["clicks"],"read_at":t})
print("rows",n,"last7",tot(days[-7:]) if days else rows[0])
