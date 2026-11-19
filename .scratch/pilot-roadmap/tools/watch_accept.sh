#!/bin/bash
O="$1"; last=""; since=$(date +%s)
for i in $(seq 1 800); do
  if grep -q "^exit=" "$O" 2>/dev/null; then echo "FINISHED $(date +%H:%M:%S)"; cut -c1-400 "$O"; exit 0; fi
  cur=$(find "$HOME/smi-h2/outputs/review" "$HOME/smi-h2/outputs/validator" -path '*/runs/accept-*/stdout.log' -newermt "$(date -v-90M '+%Y-%m-%d %H:%M:%S')" -exec stat -f %z {} \; 2>/dev/null | tr '\n' ' ')
  if [ "$cur" != "$last" ]; then last="$cur"; since=$(date +%s); fi
  if [ -n "$cur" ] && [ $(( $(date +%s) - since )) -gt 720 ]; then echo "STAGNANT since $(date -r $since +%H:%M:%S) sizes: $cur"; exit 2; fi
  sleep 15
done
echo "watch timeout"; exit 3
