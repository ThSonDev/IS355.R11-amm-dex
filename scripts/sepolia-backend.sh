#!/usr/bin/env bash
# sepolia-backend.sh (QA-31): Kubo + the backend against Sepolia (or an anvil fork of it). No Anvil, no frontend.
# Usage: scripts/sepolia-backend.sh
# Env (required): SEPOLIA_RPC_URL, RECEIPT_ISSUER_PRIVATE_KEY (0x..., the Backend wallet)
# Env (optional): LOG_CHUNK_BLOCKS  blocks per eth_getLogs call in the listener (default 10, fits Alchemy free tier).
#   LISTENER_START_BLOCK  first block the listener scans, used only when backend/data-sepolia has no cursor yet;
#   skips the catch-up from deployBlock (about one call per 10 blocks). Swaps before this block get no receipt.
#   e.g.  export RECEIPT_ISSUER_PRIVATE_KEY=$(cast wallet private-key --account backend)
# The key is only read from the environment, never printed or written. State lives in backend/data-sepolia
# (memos, listener cursor, logs, Kubo repo; gitignored). Auditor keys and keys/server_master_key as in dev.sh.
# Ctrl+C stops everything this script started.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:$HOME/.foundry/bin"

DEPLOY=deployments/sepolia.json
DATA=backend/data-sepolia
KUBO_API=http://127.0.0.1:5001
BACKEND_URL=http://127.0.0.1:8000
PY=.venv/bin/python

for v in SEPOLIA_RPC_URL RECEIPT_ISSUER_PRIVATE_KEY; do
  [ -n "${!v:-}" ] || { echo "error: $v is not set" >&2; exit 1; }
done
[[ "$RECEIPT_ISSUER_PRIVATE_KEY" =~ ^0x[0-9a-fA-F]{64}$ ]] || { echo "error: RECEIPT_ISSUER_PRIVATE_KEY must be 0x + 64 hex" >&2; exit 1; }
for t in cast python3 curl; do command -v "$t" >/dev/null || { echo "error: $t not found" >&2; exit 1; }; done
[ -x "$PY" ] && [ -f "$DEPLOY" ] || { echo "error: need $PY and $DEPLOY" >&2; exit 1; }
if curl -s -o /dev/null --max-time 1 "$BACKEND_URL"; then echo "error: something already answers on $BACKEND_URL" >&2; exit 1; fi

# cast reads ETH_RPC_URL, which keeps the URL (it may hold an API key) off the command line.
export ETH_RPC_URL="$SEPOLIA_RPC_URL"
[ "$(cast chain-id)" = 11155111 ] || { echo "error: SEPOLIA_RPC_URL is not Sepolia (chain id 11155111)" >&2; exit 1; }
dep() { python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(eval(sys.argv[2]))' "$DEPLOY" "$1"; }
REGISTRY=$(dep 'd["contracts"]["DEXRegistry"]["address"]')
FROM=$(dep 'd["deployBlock"]')

# The key goes through the environment only (no argv); print the public address and check its role.
ISSUER=$("$PY" -c 'import os;from eth_account import Account;print(Account.from_key(os.environ["RECEIPT_ISSUER_PRIVATE_KEY"]).address)')
role=$(cast call "$REGISTRY" "RECEIPT_ISSUER_ROLE()(bytes32)")
[ "$(cast call "$REGISTRY" "hasRole(bytes32,address)(bool)" "$role" "$ISSUER")" = true ] \
  || { echo "error: $ISSUER does not hold RECEIPT_ISSUER_ROLE on the Registry" >&2; exit 1; }
echo "Issuer $ISSUER, balance $(cast balance "$ISSUER" --ether) ETH (needs gas for attachReceipt)"

echo "Head block $(cast block-number), deployBlock $FROM (LISTENER_START_BLOCK skips the catch-up)"

mkdir -p "$DATA" keys
if [ -n "${LISTENER_START_BLOCK:-}" ] && [ ! -f "$DATA/listener_state.json" ]; then
  [[ "$LISTENER_START_BLOCK" =~ ^[0-9]+$ ]] || { echo "error: LISTENER_START_BLOCK must be a block number" >&2; exit 1; }
  python3 -c 'import json,sys;json.dump({"chainId":11155111,"genesisHash":sys.argv[1],"lastProcessedBlock":int(sys.argv[2])-1},open(sys.argv[3],"w"))' \
    "$(cast block 0 --field hash)" "$LISTENER_START_BLOCK" "$DATA/listener_state.json"
  echo "Listener cursor set to start at block $LISTENER_START_BLOCK"
fi
PIDS=(); KUBO_CONTAINER=""
kill_tree() { local c; for c in $(pgrep -P "$1" 2>/dev/null || true); do kill_tree "$c" "$2"; done; kill "-$2" "$1" 2>/dev/null || true; }
cleanup() {
  trap - EXIT INT TERM
  local p; for p in "${PIDS[@]}"; do kill_tree "$p" TERM; done
  [ -z "$KUBO_CONTAINER" ] || docker stop "$KUBO_CONTAINER" >/dev/null 2>&1 || true
  for p in "${PIDS[@]}"; do wait "$p" 2>/dev/null || true; done
}
trap cleanup EXIT INT TERM
wait_for() { # wait_for <name> <pid or ""> <cmd...>
  local name=$1 pid=$2; shift 2
  for _ in $(seq 120); do
    "$@" >/dev/null 2>&1 && return 0
    [ -z "$pid" ] || kill -0 "$pid" 2>/dev/null || { echo "error: $name exited, see $DATA/*.log" >&2; exit 1; }
    sleep 0.5
  done
  echo "error: $name not ready after 60 s, see $DATA/*.log" >&2; exit 1
}
kubo_up() { curl -sf --max-time 2 -X POST "$KUBO_API/api/v0/version"; }

# Kubo, as dev.sh does (reuse one that answers; else local ipfs; else docker), with its own repo under $DATA/ipfs
if kubo_up >/dev/null; then
  echo "Kubo already running on $KUBO_API, reusing it."
else
  mkdir -p "$DATA/ipfs"
  if command -v ipfs >/dev/null; then
    export IPFS_PATH="$PWD/$DATA/ipfs"
    [ -f "$IPFS_PATH/config" ] || ipfs init -p test >/dev/null
    ipfs daemon --offline >"$DATA/kubo.log" 2>&1 &
    PIDS+=($!); KUBO_PID=$!
  elif command -v docker >/dev/null; then
    KUBO_CONTAINER=amm-dex-kubo
    docker rm -f "$KUBO_CONTAINER" >/dev/null 2>&1 || true
    docker run -d --rm --name "$KUBO_CONTAINER" --user "$(id -u):$(id -g)" -p 127.0.0.1:5001:5001 -p 127.0.0.1:8080:8080 \
      -v "$PWD/$DATA/ipfs:/data/ipfs" ipfs/kubo:v0.43.1 daemon --offline --migrate=true >"$DATA/kubo.log"
    KUBO_PID=""
  else
    echo "error: need ipfs or docker for Kubo" >&2; exit 1
  fi
  wait_for Kubo "${KUBO_PID:-}" kubo_up
fi

[ -f keys/auditor_public.pem ] || "$PY" backend/scripts/gen_keys.py >/dev/null  # also prints a master key: not used
if [ -z "${SERVER_MASTER_KEY:-}" ]; then
  [ -f keys/server_master_key ] || { umask 077; python3 -c 'import secrets;print(secrets.token_hex(32))' >keys/server_master_key; }
  SERVER_MASTER_KEY=$(cat keys/server_master_key)
fi
LOG_CHUNK_BLOCKS="${LOG_CHUNK_BLOCKS:-10}" RPC_URL="$SEPOLIA_RPC_URL" CHAIN_ID=11155111 DEPLOYMENTS_PATH="$DEPLOY" DATA_DIR="$DATA" IPFS_API="$KUBO_API" \
  SERVER_MASTER_KEY="$SERVER_MASTER_KEY" "$PY" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 >"$DATA/backend.log" 2>&1 &
PIDS+=($!)
wait_for backend "$!" curl -sf "$BACKEND_URL/health"
echo "Ready: backend $BACKEND_URL | Kubo $KUBO_API | logs in $DATA/*.log"
wait -n "${PIDS[@]}" || true
echo "A process exited, stopping the rest, see $DATA/*.log" >&2
