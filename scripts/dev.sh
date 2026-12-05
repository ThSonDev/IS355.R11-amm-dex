#!/usr/bin/env bash
# dev.sh: the whole local stack (ARCHITECTURE 10). Anvil -> deploy/seed (only when needed) -> Kubo ->
# token list (only when the Registry has none) -> backend (:8000) -> frontend (:5173) -> role table.
# Usage: scripts/dev.sh [--fresh]   --fresh drops the Anvil state, local deployments and backend/data.
# Env:   RPC_URL (default http://127.0.0.1:8545); MNEMONIC and DEPLOYER_PRIVATE_KEY are read by the
#        forge scripts (leave unset for Anvil: the pre-funded accounts are used).
#        SERVER_MASTER_KEY overrides keys/server_master_key. Kubo: `ipfs` if installed, else docker.
# Ctrl+C stops every process (and the Kubo container) this script started.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:$HOME/.foundry/bin"

RPC_URL="${RPC_URL:-http://127.0.0.1:8545}"
PORT="${RPC_URL##*:}"
STATE=.anvil/state.json
ADDRS=deployments/31337.addresses.json
KUBO_API=http://127.0.0.1:5001
BACKEND_URL=http://127.0.0.1:8000
FRONTEND_URL=http://127.0.0.1:5173
PY=.venv/bin/python
# Public Anvil mnemonic: wallet #0 is Admin (token list), #5 is the Backend (receipt issuer). Local chain only.
ANVIL_MNEMONIC="test test test test test test test test test test test junk"

for t in anvil forge cast python3 curl npm; do
  command -v "$t" >/dev/null || { echo "error: $t not found, see docs/SETUP.md section 2" >&2; exit 1; }
done
[ -x "$PY" ] || { echo "error: $PY missing, create the venv first (docs/SETUP.md section 4)" >&2; exit 1; }
for url in "$RPC_URL" "$BACKEND_URL" "$FRONTEND_URL"; do
  if curl -s -o /dev/null --max-time 1 "$url" || cast chain-id --rpc-url "$url" >/dev/null 2>&1; then
    echo "error: something already answers on $url (stop it first, see scripts/doctor.sh)" >&2; exit 1
  fi
done

if [ "${1:-}" = "--fresh" ]; then
  rm -rf .anvil "$ADDRS" deployments/anvil.json backend/data
  echo "State dropped. Reset the MetaMask account (Settings > Advanced > Clear activity tab data)."
elif [ -n "${1:-}" ]; then
  echo "usage: scripts/dev.sh [--fresh]" >&2; exit 2
fi
mkdir -p .anvil

PIDS=()          # processes this script started (trees are killed on exit)
KUBO_CONTAINER="" # set when this script started the Kubo container
ANVIL=""

kill_tree() { # kill_tree <pid> <signal>
  local c
  for c in $(pgrep -P "$1" 2>/dev/null || true); do kill_tree "$c" "$2"; done
  kill "-$2" "$1" 2>/dev/null || true
}
cleanup() {
  trap - EXIT INT TERM
  local p
  for p in "${PIDS[@]}"; do kill_tree "$p" TERM; done
  [ -z "$KUBO_CONTAINER" ] || docker stop "$KUBO_CONTAINER" >/dev/null 2>&1 || true
  # SIGINT makes Anvil dump its state before exiting
  [ -z "$ANVIL" ] || { kill -INT "$ANVIL" 2>/dev/null; wait "$ANVIL" 2>/dev/null || true; }
  for p in "${PIDS[@]}"; do wait "$p" 2>/dev/null || true; done
}
trap cleanup EXIT INT TERM

# wait_for <name> <pid or ""> <cmd...>: poll up to 60 s; fail early if the process died.
wait_for() {
  local name=$1 pid=$2; shift 2
  for _ in $(seq 120); do
    "$@" >/dev/null 2>&1 && return 0
    [ -z "$pid" ] || kill -0 "$pid" 2>/dev/null || { echo "error: $name exited, see .anvil/*.log" >&2; exit 1; }
    sleep 0.5
  done
  echo "error: $name not ready after 60 s, see .anvil/*.log" >&2; exit 1
}
kubo_up() { curl -sf --max-time 2 -X POST "$KUBO_API/api/v0/version"; }

# 1. Anvil
anvil --port "$PORT" --block-time 2 --state "$STATE" >.anvil/anvil.log 2>&1 &
ANVIL=$!
wait_for anvil "$ANVIL" cast chain-id --rpc-url "$RPC_URL"

# 2. Deploy + seed (only when the chain has no deployment yet)
# The last contract Deploy creates must have code on this chain. An addresses file without StakingRewards
# comes from an older Deploy.s.sol and is deployed again.
deployed=0
if [ -f "$ADDRS" ]; then
  last=$(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["DEXRegistry"] if "StakingRewards" in d else "")' "$ADDRS")
  [ -n "$last" ] && [ "$(cast code "$last" --rpc-url "$RPC_URL")" != "0x" ] && deployed=1
fi
if [ "$deployed" = 0 ]; then
  (cd contracts && forge script script/Deploy.s.sol --rpc-url "$RPC_URL" --broadcast >/dev/null \
    && forge script script/Seed.s.sol --rpc-url "$RPC_URL" --broadcast >/dev/null)
  echo "Deployed and seeded."
else
  echo "Already deployed, skipping deploy and seed."
fi
python3 scripts/export-deployments.py --chain anvil

# 3. Kubo (reuse one that already answers; otherwise a local `ipfs` repo in .anvil/ipfs, else docker)
if kubo_up >/dev/null; then
  echo "Kubo already running on $KUBO_API, reusing it."
else
  mkdir -p .anvil/ipfs
  if command -v ipfs >/dev/null; then
    export IPFS_PATH="$PWD/.anvil/ipfs"
    [ -f "$IPFS_PATH/config" ] || ipfs init -p test >/dev/null
    ipfs daemon --offline >.anvil/kubo.log 2>&1 &
    PIDS+=($!); KUBO_PID=$!
  elif command -v docker >/dev/null; then
    KUBO_CONTAINER=amm-dex-kubo
    docker rm -f "$KUBO_CONTAINER" >/dev/null 2>&1 || true
    docker run -d --rm --name "$KUBO_CONTAINER" --user "$(id -u):$(id -g)" -p 127.0.0.1:5001:5001 -p 127.0.0.1:8080:8080 \
      -v "$PWD/.anvil/ipfs:/data/ipfs" ipfs/kubo:v0.43.1 daemon --offline --migrate=true >.anvil/kubo.log
    KUBO_PID=""
  else
    echo "error: need ipfs or docker for Kubo (docs/SETUP.md)" >&2; exit 1
  fi
  wait_for Kubo "${KUBO_PID:-}" kubo_up
fi

# 4. Token list, only when the Registry has none (a restart keeps the one already published)
registry=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["DEXRegistry"])' "$ADDRS")
cid=$(cast call "$registry" "tokenListCID()(string)" --rpc-url "$RPC_URL" | tr -d '"')
if [ -z "$cid" ]; then
  ADMIN_PRIVATE_KEY=$(cast wallet private-key --mnemonic "$ANVIL_MNEMONIC" --mnemonic-index 0) \
    RPC_URL="$RPC_URL" IPFS_API_URL="$KUBO_API" "$PY" backend/scripts/publish_tokenlist.py \
    --deployment deployments/anvil.json | sed -n '/Token List CID/,+1p'
else
  echo "Token list already published: $cid"
fi

# 5. Backend: Auditor keys and the master key are created once (keys/ is gitignored)
mkdir -p keys
[ -f keys/auditor_public.pem ] || "$PY" backend/scripts/gen_keys.py >/dev/null  # also prints a master key: not used
if [ -z "${SERVER_MASTER_KEY:-}" ]; then
  [ -f keys/server_master_key ] || { umask 077; python3 -c 'import secrets;print(secrets.token_hex(32))' >keys/server_master_key; }
  SERVER_MASTER_KEY=$(cat keys/server_master_key)
fi
RECEIPT_ISSUER_PRIVATE_KEY=$(cast wallet private-key --mnemonic "$ANVIL_MNEMONIC" --mnemonic-index 5) \
  SERVER_MASTER_KEY="$SERVER_MASTER_KEY" RPC_URL="$RPC_URL" IPFS_API="$KUBO_API" \
  "$PY" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 >.anvil/backend.log 2>&1 &
PIDS+=($!)
wait_for backend "$!" curl -sf "$BACKEND_URL/health"

# 6. Frontend
[ -d frontend/node_modules ] || (cd frontend && npm ci --no-audit --no-fund --loglevel=error)
(cd frontend && exec npm run dev -- --host 127.0.0.1 --port 5173 --strictPort) >.anvil/frontend.log 2>&1 &
PIDS+=($!)
wait_for frontend "$!" curl -sf "$FRONTEND_URL"

(cd contracts && forge script script/Roles.s.sol --rpc-url "$RPC_URL") | sed -n '/== Logs ==/,$p'
echo "Ready: chain $RPC_URL | backend $BACKEND_URL | frontend $FRONTEND_URL | Kubo $KUBO_API"
echo "Ctrl+C stops everything (Anvil state saved to $STATE). Logs: .anvil/*.log"
wait -n "$ANVIL" "${PIDS[@]}" || true
echo "A process exited, stopping the rest, see .anvil/*.log" >&2
