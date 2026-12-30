#!/bin/bash
# herdr CLI wrapper: runs the terminal host of harness/config.json.
exec "$(python3 "$(dirname "$0")/settings.py" terminal_host)" "$@"
