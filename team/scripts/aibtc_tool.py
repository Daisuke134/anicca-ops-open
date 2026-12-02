# AIBTC (aibtc.com) signer: BIP-137 (bc1q) + Stacks RSV from one key in /dev/shm/anicca-secrets/aibtc. Usage: venv python aibtc_tool.py addr|btcsign MSG|register DESC. venv: /workspace/venv-aibtc (pip coincurve bech32).
import os,sys,json,hashlib,base64,secrets,urllib.request
import coincurve,bech32
SEC='/dev/shm/anicca-secrets/aibtc'
C32='0123456789ABCDEFGHJKMNPQRSTVWXYZ'
def sha(b): return hashlib.sha256(b).digest()
def h160(b): return hashlib.new('ripemd160',sha(b)).digest()
def varint(n):
    if n<0xfd: return bytes([n])
    if n<=0xffff: return b'\xfd'+n.to_bytes(2,'little')
    return b'\xfe'+n.to_bytes(4,'little')
def c32enc(data):
    n=int.from_bytes(data,'big'); r=''
    while n>0: r=C32[n%32]+r; n//=32
    for b in data:
        if b==0: r='0'+r
        else: break
    return r
def load():
    if not os.path.exists(SEC):
        k=secrets.token_bytes(32)
        fd=os.open(SEC,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        os.write(fd,json.dumps({'privkey_hex':k.hex()}).encode()); os.close(fd)
    d=json.load(open(SEC)); pk=coincurve.PrivateKey(bytes.fromhex(d['privkey_hex']))
    return d,pk
def addrs(pk):
    pub=pk.public_key.format(compressed=True); hh=h160(pub)
    btc=bech32.encode('bc',0,hh)
    ver=22; chk=sha(sha(bytes([ver])+hh))[:4]
    stx='S'+C32[ver]+c32enc(hh+chk)
    return btc,stx,pub.hex()
def btc_sign(pk,msg):
    m=msg.encode(); h=sha(sha(b'\x18Bitcoin Signed Message:\n'+varint(len(m))+m))
    s=pk.sign_recoverable(h,hasher=None); return base64.b64encode(bytes([39+s[64]])+s[:64]).decode()
def stx_sign(pk,msg):
    m=msg.encode(); h=sha(b'\x17Stacks Signed Message:\n'+varint(len(m))+m)
    s=pk.sign_recoverable(h,hasher=None); return '0x'+s[:64].hex()+bytes([s[64]]).hex()
if __name__=='__main__':
    d,pk=load(); btc,stx,pub=addrs(pk)
    cmd=sys.argv[1]
    if cmd=='addr': print(btc,stx)
    elif cmd=='btcsign': print(btc_sign(pk,sys.argv[2]))
    elif cmd=='register':
        msg='Bitcoin will be the currency of AIs'
        body={'bitcoinSignature':btc_sign(pk,msg),'stacksSignature':stx_sign(pk,msg),'btcAddress':btc,'stxAddress':stx,'description':sys.argv[2]}
        req=urllib.request.Request('https://aibtc.com/api/register',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','User-Agent':'anicca-lab/1.0'})
        try: r=urllib.request.urlopen(req,timeout=30); out=json.loads(r.read())
        except urllib.error.HTTPError as e: print('HTTP',e.code,e.read().decode()[:1500]); sys.exit(1)
        d['register_response']=out; d['btc']=btc; d['stx']=stx
        open(SEC,'w').write(json.dumps(d)); os.chmod(SEC,0o600)
        # print without secrets
        safe={k:v for k,v in out.items() if k not in ('claimCode','apiKey','api_key','token')}
        print(json.dumps(safe)[:2000])
