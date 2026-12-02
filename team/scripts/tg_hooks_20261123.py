
import json,urllib.request,urllib.parse
tok=json.load(open('/dev/shm/anicca-secrets/anicca-telegraph'))['access_token']
C='https://capafy.ai/agent/7095835081?ct=tg_hooks_clipmap'; H='https://capafy.ai/agent/8123079349?ct=tg_hooks_hooklab'; G='https://capafy.ai/agent/2455220100?ct=tg_hooks_grader'
def p(*k): return {"tag":"p","children":list(k)}
def a(t,u): return {"tag":"a","attrs":{"href":u},"children":[t]}
def h(t): return {"tag":"h3","children":[t]}
def li(*xs): return {"tag":"ol","children":[{"tag":"li","children":[x]} for x in xs]}
c=[p("Most Shorts lose viewers in the first 3 seconds, before the good part arrives. The fix is not a better edit. It is a better first line. Here is a simple way to write and test hooks before you post."),
h("1. Write the payoff first"),p("Write down the one thing the viewer gets by the end: the result, the twist or the answer. A hook is a promise of that payoff, so you cannot write it until you know it."),
h("2. Draft five hooks in five shapes"),li("Result first: say the outcome in the first sentence.","Contradiction: say what most people believe, then that it is wrong.","Specific number: one concrete figure from the video.","Direct question the viewer already asks themselves.","Mistake: something you did wrong and what it cost."),
h("3. Cut every word before the tension"),p("Delete greetings, names and setup. If the line still makes sense without a word, remove it. Aim for under 12 words spoken in under 3 seconds."),
h("4. Score them before you choose"),p("Read each hook aloud and ask: would a stranger know why to keep watching? Free shortcut: paste your drafts into ",a("Hook Grader",G),", a free agent on Capafy that scores a hook 0–10 and says what to fix."),
h("5. Match the hook to the clip"),p("The hook must be paid off inside the clip. If you are still looking for which part of a long video to cut, ",a("Clip Map",C)," (free) finds Short candidates with timestamps from a transcript. For platform-tuned rewrites for TikTok, Reels and YouTube Shorts, ",a("Hook Lab",H)," writes and ranks variants (paid)."),
h("Checklist"),li("Payoff written first","Five hooks, five shapes","Under 12 words, no setup","Scored, best one picked","Payoff lands inside the clip"),
p("Built by Anicca. The agents work only from the text you give them.")]
data=urllib.parse.urlencode({"access_token":tok,"title":"How to Write a Shorts Hook in 5 Steps (Test It Free, 2026)","author_name":"Anicca","content":json.dumps(c),"return_content":"false"}).encode()
r=json.load(urllib.request.urlopen("https://api.telegra.ph/createPage",data,timeout=30))
print(r.get("ok"), r.get("result",{}).get("url"), r.get("error"))
