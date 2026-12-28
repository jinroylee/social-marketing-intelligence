#!/bin/bash
# Wait for ONE result file (a single test -f every 60 s: no tree walk).
f="$1"; until [ -f "$f" ]; do sleep 60; done; head -c 2500 "$f"
