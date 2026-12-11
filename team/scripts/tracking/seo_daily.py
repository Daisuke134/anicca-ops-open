#!/usr/bin/env python3
"""GSC per-day clicks/impressions/CTR/position for https://aniccaai.com/ (last 28d) + top pages (28d).
Also pulls generative-AI (AI Overviews/AI Mode) clicks/impressions via scope=generativeAi
(Search Console API, 2026-12-09: https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms).
Creds /dev/shm/anicca-secrets/gsc-adc.json (same as marketing/seo/gsc.py). Upserts metrics/seo-daily.csv."""
import json,urllib.request,urllib.parse,datetime,sys
sys.path.insert(0,"/workspace/team/scripts/tracking"); from common import *
SITE="https://aniccaai.com/"; t=now()
F=["date","kind","page","clicks","impressions","ctr","position","read_at","source","genai_clicks","genai_impressions"]
src="Google Search Console searchAnalytics sc property https://aniccaai.com/"
gsrc=src+" scope=generativeAi (AI Overviews/AI Mode, API 2026-12-09)"
e=datetime.date.today()-datetime.timedelta(days=2); s=e-datetime.timedelta(days=27); rows=[]
try:
    d=json.load(open(f"{S}/gsc-adc.json"))
    tok=json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token",urllib.parse.urlencode({"client_id":d["client_id"],"client_secret":d["client_secret"],"refresh_token":d["refresh_token"],"grant_type":"refresh_token"}).encode()))["access_token"]
    H={"Authorization":"Bearer "+tok,"x-goog-user-project":d["quota_project_id"],"Content-Type":"application/json"}
    def q(dims,scope=None,row_limit=25):
        body={"startDate":str(s),"endDate":str(e),"dimensions":dims,"rowLimit":row_limit}
        if scope: body["scope"]=scope
        u=f"https://www.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(SITE,safe='')}/searchAnalytics/query"
        return json.load(urllib.request.urlopen(urllib.request.Request(u,json.dumps(body).encode(),H,method="POST"))).get("rows",[])
    genai_err=None
    try:
        g_by_date={r["keys"][0]:r for r in q(["date"],"generativeAi",100)}
        g_pages=q(["page"],"generativeAi")
    except Exception as x:
        genai_err=err(x); g_by_date={}; g_pages=[]
    def gi(g,k): return int(g[k]) if g else (genai_err if genai_err else 0)
    seen=set()
    for r in q(["date"]):
        seen.add(r["keys"][0]); g=g_by_date.get(r["keys"][0])
        rows.append(dict(date=r["keys"][0],kind="day",page="",clicks=r["clicks"],impressions=r["impressions"],ctr=round(r["ctr"],4),position=round(r["position"],2),read_at=t,source=src,genai_clicks=gi(g,"clicks"),genai_impressions=gi(g,"impressions")))
    for dk,g in g_by_date.items():   # genai-only day the web query omitted (0 web impressions, real genai rows)
        if dk not in seen:
            seen.add(dk); rows.append(dict(date=dk,kind="day",page="",clicks=0,impressions=0,ctr="",position="",read_at=t,source=src+" (no row returned = 0 impressions)",genai_clicks=int(g["clicks"]),genai_impressions=int(g["impressions"])))
    i=s
    while i<=e:   # GSC omits days with zero impressions -> those are real zeros per GSC, mark explicitly
        if str(i) not in seen: rows.append(dict(date=str(i),kind="day",page="",clicks=0,impressions=0,ctr="",position="",read_at=t,source=src+" (no row returned = 0 impressions)",genai_clicks=genai_err if genai_err else 0,genai_impressions=genai_err if genai_err else 0))
        i+=datetime.timedelta(days=1)
    for r in q(["page"])[:10]:
        rows.append(dict(date=f"{s}..{e}",kind="top_page_28d",page=r["keys"][0],clicks=r["clicks"],impressions=r["impressions"],ctr=round(r["ctr"],4),position=round(r["position"],2),read_at=t,source=src,genai_clicks="",genai_impressions=""))
    for r in g_pages[:10]:   # genai exposes no position and no query dimension
        rows.append(dict(date=f"{s}..{e}",kind="genai_top_page_28d",page=r["keys"][0],clicks=r["clicks"],impressions=r["impressions"],ctr=round(r["ctr"],4) if "ctr" in r else "",position="",read_at=t,source=gsrc,genai_clicks=int(r["clicks"]),genai_impressions=int(r["impressions"])))
except Exception as x:
    rows.append(dict(date=str(e),kind="day",clicks=err(x),impressions=err(x),ctr=err(x),position=err(x),read_at=t,source=src))
n=upsert(f"{M}/seo-daily.csv",F,rows,["date","kind","page"])
days=sorted([r for r in rows if r["kind"]=="day" and isinstance(r["clicks"],(int,float))],key=lambda r:r["date"])
def tot(L): return dict(clicks=sum(r["clicks"] for r in L),impressions=sum(r["impressions"] for r in L))
gdays=[r for r in rows if r["kind"]=="day" and isinstance(r.get("genai_clicks"),(int,float))]
def gtot(L): return dict(clicks=sum(r["genai_clicks"] for r in L),impressions=sum(r["genai_impressions"] for r in L))
genai=dict(read_at=t,range=f"{s}..{e}",error=genai_err,source=gsrc) if genai_err else dict(read_at=t,range=f"{s}..{e}",last7=gtot(gdays[-7:]),prev7=gtot(gdays[-14:-7]),days=[{k:r[k] for k in("date","genai_clicks","genai_impressions")} for r in gdays],top_pages=[{k:r[k] for k in("page","clicks","impressions")} for r in rows if r["kind"]=="genai_top_page_28d"][:5],source=gsrc)
summary("seo",{"read_at":t,"range":f"{s}..{e}","last7":tot(days[-7:]),"prev7":tot(days[-14:-7]),"days":[{k:r[k] for k in("date","clicks","impressions","position")} for r in days],"top_pages":[{k:r[k] for k in("page","clicks","impressions","position")} for r in rows if r["kind"]=="top_page_28d"][:5],"genai":genai,"source":src} if days else {"error":rows[0]["clicks"],"read_at":t,"genai":genai})
print("rows",n,"last7",tot(days[-7:]) if days else rows[0],"genai_last7",gtot(gdays[-7:]) if (gdays and not genai_err) else genai_err)
