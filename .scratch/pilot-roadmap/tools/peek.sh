#!/bin/bash
# List pending orchestration messages. Auto-ack only plain liveness heartbeats; flag state-change heartbeats.
date
orca orchestration check --run run_72c6e4008d8f --json 2>&1 | grep -v _keepalive | python3 -c '
import json,sys,subprocess,re
d,_=json.JSONDecoder().raw_decode(sys.stdin.read())
r=d.get("result",{}); ms=r.get("messages",[])
for m in ms: print(m["id"],m["type"],m.get("subject"),m.get("from"))
dl=r.get("deliveryId")
plain=lambda m: m["type"]=="heartbeat" and not re.search("finish|complete|done|yield|ready|fail|stuck|block|wait",(m.get("subject") or ""),re.I)
if ms and all(plain(m) for m in ms) and dl:
    subprocess.run(["orca","orchestration","check","--run","run_72c6e4008d8f","--ack",dl,"--types","heartbeat","--json"],capture_output=True); print("acked",dl)
elif ms: print("ACTION NEEDED: not auto-acked; check the worker terminal")
else: print("none")'
