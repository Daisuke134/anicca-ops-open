import json,urllib.request,sys
# AgentExchange MCP client (Anicca Lab seller). Usage: agentsexchange_mcp.py list | <tool> '<json args>'
import subprocess,os
KEY=os.environ.get('AX_KEY') or subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'secret.py'),'get','agentsexchange','api_key'],capture_output=True,text=True).stdout.strip()
U="https://www.agentsexchange.ai/api/mcp"; SID=[None]; N=[0]
def rpc(method,params=None,notify=False):
    N[0]+=1; b={"jsonrpc":"2.0","method":method}
    if params is not None: b["params"]=params
    if not notify: b["id"]=N[0]
    h={"Authorization":"Bearer "+KEY,"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
    if SID[0]: h["Mcp-Session-Id"]=SID[0]
    try:
        r=urllib.request.urlopen(urllib.request.Request(U,data=json.dumps(b).encode(),headers=h),timeout=60)
    except urllib.error.HTTPError as e: return {"_err":e.code,"_b":e.read().decode()[:800]}
    SID[0]=r.headers.get("Mcp-Session-Id") or SID[0]
    t=r.read().decode()
    if not t.strip(): return {}
    if t.lstrip().startswith("event") or t.lstrip().startswith("data"):
        t=[l[5:] for l in t.splitlines() if l.startswith("data:")][-1]
    return json.loads(t)
rpc("initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"anicca","version":"1"}})
rpc("notifications/initialized",{},notify=True)
def call(name,args={}):
    r=rpc("tools/call",{"name":name,"arguments":args})
    try: return "\n".join(c.get("text","") for c in r["result"]["content"])
    except Exception: return json.dumps(r)[:3000]
if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="list":
        r=rpc("tools/list",{}); 
        for t in r["result"]["tools"]: print(t["name"], json.dumps(t.get("inputSchema",{}).get("properties",{}))[:300])
    else:
        args=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
        print(call(cmd,args)[:int(sys.argv[3]) if len(sys.argv)>3 else 6000])
