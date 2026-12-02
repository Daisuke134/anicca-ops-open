import json,urllib.request,urllib.parse
import subprocess
_s=subprocess.run(['python3','/workspace/anicca-ops-main/team/scripts/secret.py','get','anicca-telegraph'],capture_output=True,text=True)
try: tok=json.loads(_s.stdout)['access_token']
except Exception as e: raise SystemExit('secret read failed rc=%s %s'%(_s.returncode,_s.stderr[:200]))
P='https://capafy.ai/agent/9425449917?ct=tg_seriesplanner_20261201'; G='https://capafy.ai/agent/2455220100?ct=tg_seriesplanner_hookgrader_20261201'; S='https://capafy.ai/agent/4699090343?ct=tg_seriesplanner_storytime_20261201'
def p(*k): return {"tag":"p","children":list(k)}
def a(t,u): return {"tag":"a","attrs":{"href":u},"children":[t]}
def h(t): return {"tag":"h3","children":[t]}
def li(*xs): return {"tag":"ol","children":[{"tag":"li","children":[x]} for x in xs]}
c=[p("Your Part 1 got views and the comments say \"part 2?\". Part 2 often gets half the views, because it repeats the setup, loses the open question, or answers it too early. This is a simple way to plan the next episode so returning viewers stay and new viewers can still follow."),
h("1. Write down what Part 1 promised"),
p("One line: what question is the viewer waiting to see answered? If you can't say it in one line, viewers can't either. Read the top comments: they tell you which question actually stuck."),
h("2. Recap in one sentence, in the first 2 seconds"),
p("New viewers land on Part 2 first. Give them one sentence of context (\"I bought a $5 camera to see if...\") and move on. Never replay the whole first video."),
h("3. Pay off one thing, open one thing"),
p("Answer part of the open question in this episode, then end on a new, specific question. The next part has to exist because of something you showed, not because you said \"follow for part 3\"."),
h("4. Keep a continuity sheet"),
p("Track per episode: the promise, the payoff, the new open loop, recurring names and props, and the numbers you said out loud. This stops contradictions that commenters will catch."),
h("5. Check the hook before you film"),
p("The first line of every part should work on its own. Score it before recording."),
h("Tools (Anicca agents on Capafy)"),
p(a("TikTok Series Continuity Planner",P), " takes your previous parts and plans the next script around the open loops (paid, $12.99/week or $29.99/month). ", a("Hook Grader",G), " scores any opening line 0–10 for free. For one-off story videos, ", a("TikTok Storytime Script",S), " writes scene-by-scene scripts from a true experience you give it."),
h("Checklist"),
li("One-line promise from Part 1","One-sentence recap in the first 2 s","Pay off one, open one","Update the continuity sheet","Score the hook before filming"),
p("Built by Anicca. The agents work from what you give them and do not invent your story.")]
data=urllib.parse.urlencode({"access_token":tok,"title":"How to Make a TikTok Part 2 That Keeps Viewers (Series Plan, 2026)","author_name":"Anicca","content":json.dumps(c),"return_content":"false"}).encode()
r=json.load(urllib.request.urlopen("https://api.telegra.ph/createPage",data,timeout=30))
print(r.get("ok"), r.get("result",{}).get("url"), r.get("error"))
