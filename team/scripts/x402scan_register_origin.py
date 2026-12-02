#!/usr/bin/env python3
"""Register an origin with x402scan via SIWX (Sign-In-With-X, EIP-4361/Base).

Mirrors @x402/extensions createSIWxPayload/encodeSIWxHeader + siwe's prepareMessage:
  1. POST register-origin unauthenticated -> 402 with extensions['sign-in-with-x'].info
  2. Build the EIP-4361 message from that info, sign with the wallet key (EIP-191)
  3. POST again with the base64(JSON payload) in the SIGN-IN-WITH-X header
Never prints the private key; only the derived public address.
"""
import base64
import json
import os
import sys
import urllib.request

from eth_account import Account
from eth_account.messages import encode_defunct

REGISTRY = "https://www.x402scan.com/api/x402/registry/register-origin"
CREDS = os.environ.get("ANICCA_CREDENTIALS", "/workspace/anicca-ops-work/credentials.json")
EXPECTED = os.environ.get("SIGNER_ADDRESS", "0x6664FAD04618fe330079557CB0Bfb744276FE18A")
ORIGIN = sys.argv[1] if len(sys.argv) > 1 else "https://x402-agents.anicca-ai.workers.dev"


def load_key():
    data = json.load(open(CREDS))["credentials"]
    for e in data:
        if str(e.get("wallet_address", "")).lower() == EXPECTED.lower() and e.get("private_key"):
            return e["private_key"]
    raise SystemExit("no key for expected wallet")


def post(body_bytes, headers):
    req = urllib.request.Request(REGISTRY, data=body_bytes, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


account = Account.from_key(load_key())
assert account.address.lower() == EXPECTED.lower(), account.address
print("signer address:", account.address)

body = json.dumps({"origin": ORIGIN}).encode()
status, text = post(body, {"Content-Type": "application/json"})
print("1st status:", status)
if status != 402:
    print("body:", text[:2000])
    sys.exit(0 if 200 <= status < 300 else 1)

challenge = json.loads(text)
info = challenge["extensions"]["sign-in-with-x"]["info"]
print("challenge:", json.dumps(info))

# EIP-4361 (siwe prepareMessage) — field order fixed by the spec
lines = [
    f"{info['domain']} wants you to sign in with your Ethereum account:",
    account.address,
    "",
]
if info.get("statement"):
    lines += [info["statement"], ""]
lines += [
    f"URI: {info['uri']}",
    f"Version: {info['version']}",
    f"Chain ID: {int(info['chainId'].split(':')[1])}",
    f"Nonce: {info['nonce']}",
    f"Issued At: {info['issuedAt']}",
]
if info.get("expirationTime"):
    lines.append(f"Expiration Time: {info['expirationTime']}")
if info.get("notBefore"):
    lines.append(f"Not Before: {info['notBefore']}")
if info.get("requestId"):
    lines.append(f"Request ID: {info['requestId']}")
if info.get("resources"):
    lines.append("Resources:")
    lines += [f"- {r}" for r in info["resources"]]
message = "\n".join(lines)
print("--- message ---")
print(message)
print("--- end ---")

sig = Account.sign_message(encode_defunct(text=message), private_key=account.key).signature.hex()
if not sig.startswith("0x"):
    sig = "0x" + sig

payload = {
    "domain": info["domain"],
    "address": account.address,
    "statement": info.get("statement"),
    "uri": info["uri"],
    "version": info["version"],
    "chainId": info["chainId"],
    "type": info["type"],
    "nonce": info["nonce"],
    "issuedAt": info["issuedAt"],
    "expirationTime": info.get("expirationTime"),
    "signature": sig,
}
payload = {k: v for k, v in payload.items() if v is not None}
header = base64.b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()

status2, text2 = post(body, {"Content-Type": "application/json", "SIGN-IN-WITH-X": header})
print("2nd status:", status2)
print("body:", text2[:4000])
open(os.environ.get("RESULT_PATH", "/tmp/x402scan-register-result.json"), "w").write(
    json.dumps({"origin": ORIGIN, "status": status2, "body": text2, "challenge": info}, ensure_ascii=False, indent=1)
)
sys.exit(0 if 200 <= status2 < 300 else 1)
