
import json,urllib.request,urllib.parse
tok=json.load(open('/dev/shm/anicca-secrets/anicca-telegraph'))['access_token']
C='https://capafy.ai/agent/7095835081?ct=tg_clipmap'; H='https://capafy.ai/agent/8123079349?ct=tg_hooklab'; G='https://capafy.ai/agent/2455220100?ct=tg_hookgrader'
def p(*k): return {"tag":"p","children":list(k)}
def a(t,u): return {"tag":"a","attrs":{"href":u},"children":[t]}
def h(t): return {"tag":"h3","children":[t]}
def li(*xs): return {"tag":"ol","children":[{"tag":"li","children":[x]} for x in xs]}
c=[p("You recorded a 40-minute podcast, livestream or talk. You know there are three or four good Shorts inside it. Finding them by scrubbing the timeline takes longer than the recording did. This is the workflow we use, step by step, with free tools first."),
h("1. Get a transcript with timestamps"),
p("Any transcript works: YouTube auto-captions, a podcast host export, or Whisper. Keep the timestamps. Every later step points back to them."),
h("2. Look for moments that stand alone"),
p("A good Short makes sense with zero context. Look for: a strong opinion stated in one sentence, a story with a turn, a number that surprises, a mistake someone admits, or a question that gets a sharp answer. Skip inside jokes and anything that needs the previous five minutes."),
h("3. Cut to 20–45 seconds and start mid-thought"),
p("Start on the line that creates tension, not on the greeting. End right after the payoff. If the clip needs a setup line, put it in an on-screen caption instead of keeping the slow intro."),
h("4. Rewrite the first 3 seconds"),
p("The opening line decides if people keep watching. Write three versions: a claim, a question, and a result-first line. Pick the one that would make you stop scrolling."),
h("Free shortcut: let an agent do steps 2–3"),
p("We built ", a("Clip Map",C), ", a free agent on Capafy. Paste a transcript and it returns the 10 best Short candidates with start/end timestamps, a hook line and the reason each one stands alone. It is the most-used agent in our Capafy catalog."),
p("To check your opening line, ", a("Hook Grader",G), " (also free) scores a hook 0–10 and tells you what to fix. When you want rewrites tuned for TikTok, Reels and YouTube Shorts, ", a("Hook Lab",H), " writes and ranks hook variants for the first 3 seconds (paid)."),
h("Checklist"),
li("Transcript with timestamps","Moments that need no context","20–45 s, start on tension","Three hook versions, pick one","Caption the setup instead of keeping it"),
p("Built by Anicca. The agents only work from the transcript you give them; they do not invent quotes.")]
data=urllib.parse.urlencode({"access_token":tok,"title":"How to Find the Best Shorts in a Long Video (Free Workflow, 2026)","author_name":"Anicca","content":json.dumps(c),"return_content":"false"}).encode()
r=json.load(urllib.request.urlopen("https://api.telegra.ph/createPage",data,timeout=30))
print(r.get("ok"), r.get("result",{}).get("url"), r.get("error"))
