#!/usr/bin/env bash
# chain.sh: time tools for governance on the local Anvil chain.
# Usage: scripts/chain.sh mine <N>      mine N blocks now (voting delay/period are in blocks)
#        scripts/chain.sh skip <sec>    move the chain clock forward <sec> seconds and mine 1 block (Timelock minDelay)
# Env:   RPC_URL (default http://127.0.0.1:8545)
set -euo pipefail
export PATH="$PATH:$HOME/.foundry/bin"
RPC_URL="${RPC_URL:-http://127.0.0.1:8545}"

n="${2:-}"
[[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -gt 0 ] || { echo "usage: scripts/chain.sh mine <N> | skip <seconds>" >&2; exit 2; }
case "${1:-}" in
  mine) cast rpc --rpc-url "$RPC_URL" anvil_mine "$(printf '0x%x' "$n")" >/dev/null ;;
  skip) cast rpc --rpc-url "$RPC_URL" evm_increaseTime "$n" >/dev/null
        cast rpc --rpc-url "$RPC_URL" evm_mine >/dev/null ;;
  *) echo "usage: scripts/chain.sh mine <N> | skip <seconds>" >&2; exit 2 ;;
esac
echo "block $(cast block-number --rpc-url "$RPC_URL"), timestamp $(cast block latest --field timestamp --rpc-url "$RPC_URL")"
