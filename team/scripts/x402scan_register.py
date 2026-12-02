
import json,base64,subprocess,sys,re,urllib.request
from eth_account import Account
from eth_account.messages import encode_defunct
import os; raw=subprocess.run(['python3',os.path.join(os.path.dirname(os.path.abspath(__file__)),'secret.py'),'get','anicca-treasury-base-v2'],capture_output=True,text=True).stdout  # ONE-SECRET-FILE
m=re.search(r'0x[0-9a-fA-F]{64}',raw)
if not m: print('NOKEY', len(raw)); sys.exit(1)
acct=Account.from_key(m.group(0)); del raw
print('addr',acct.address)
URL='https://www.x402scan.com/api/x402/registry/register-origin'
body=json.dumps({'origin':'https://x402-agents-production.up.railway.app'}).encode()
def post(h={}):
  req=urllib.request.Request(URL,data=body,headers={'content-type':'application/json',**h},method='POST')
  try:
    r=urllib.request.urlopen(req,timeout=60); return r.status,r.read().decode()
  except urllib.error.HTTPError as e: return e.code,e.read().decode()
st,txt=post(); info=json.loads(txt)['extensions']['sign-in-with-x']['info']
msg=(f"{info['domain']} wants you to sign in with your Ethereum account:\n{acct.address}\n\n{info['statement']}\n\n"
 f"URI: {info['uri']}\nVersion: {info['version']}\nChain ID: 8453\nNonce: {info['nonce']}\nIssued At: {info['issuedAt']}\nExpiration Time: {info['expirationTime']}")
sig=acct.sign_message(encode_defunct(text=msg)).signature.hex()
if not sig.startswith('0x'): sig='0x'+sig
payload={**info,'address':acct.address,'signature':sig}
hdr=base64.b64encode(json.dumps(payload).encode()).decode()
st,txt=post({'SIGN-IN-WITH-X':hdr})
print('HTTP',st); print(txt[:1800])

