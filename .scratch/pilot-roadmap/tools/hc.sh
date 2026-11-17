#!/bin/bash
# herdr CLI wrapper (herdr-core is installed in ~/.local/bin, not on the orchestrator's PATH).
exec "$HOME/.local/bin/herdr-core" "$@"
