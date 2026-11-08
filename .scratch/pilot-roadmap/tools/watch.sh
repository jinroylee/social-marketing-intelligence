#!/bin/bash
# Wait for the next non-heartbeat orchestration message; auto-ack heartbeat-only deliveries.
cd /Users/makinarocks/workspace/personal/social-marketing-intelligence
while true; do
  out=$(orca orchestration check --wait --types "worker_done,question,escalation" --run run_72c6e4008d8f --json 2>&1 | grep -v _keepalive)
  verdict=$(echo "$out" | python3 -c '
import json,sys
try: d=json.loads(sys.stdin.read())
except Exception: print("err"); sys.exit()
r=d.get("result",{}); ms=r.get("messages",[])
if not ms: print("none")
elif all(m["type"]=="heartbeat" for m in ms): print("hb "+(r.get("deliveryId") or ""))
else: print("real")')
  case "$verdict" in
    real) echo "$out"; exit 0;;
    hb\ *) del=${verdict#hb }; [ -n "$del" ] && orca orchestration check --run run_72c6e4008d8f --ack "$del" --types heartbeat --json >/dev/null 2>&1;;
    err) sleep 5;;
  esac
done
