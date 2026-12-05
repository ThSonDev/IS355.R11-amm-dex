#!/usr/bin/env bash
# sepolia.sh (DV-21): deploy + seed on Sepolia, verify on Etherscan, export deployments/sepolia.json,
# then fill the contract table in docs/report-assets/sepolia-links.md.
# Usage: scripts/sepolia.sh [--dry-run]
# Env (all required, nothing is read from files or printed):
#   SEPOLIA_RPC_URL, DEPLOYER_PRIVATE_KEY (0x...), ETHERSCAN_API_KEY, BACKEND_ADDRESS (public address only)
# Load them yourself first, e.g.  set -a; . ./.env; set +a
# --dry-run: simulates Deploy.s.sol against Sepolia (RPC, key, balance, gas) with no transaction.
#   Seed is not simulated: it needs the contracts to exist on chain. No file is written.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:$HOME/.foundry/bin"

DRY=0
case "${1:-}" in
  "") ;;
  --dry-run) DRY=1 ;;
  *) echo "usage: scripts/sepolia.sh [--dry-run]" >&2; exit 2 ;;
esac

missing=0
for v in SEPOLIA_RPC_URL DEPLOYER_PRIVATE_KEY ETHERSCAN_API_KEY BACKEND_ADDRESS; do
  [ -n "${!v:-}" ] || { echo "error: $v is not set" >&2; missing=1; }
done
[ "$missing" = 0 ] || exit 1
for t in forge cast python3; do
  command -v "$t" >/dev/null || { echo "error: $t not found, see docs/SETUP.md section 2" >&2; exit 1; }
done
# The private key stays out of argv (the scripts read DEPLOYER_PRIVATE_KEY themselves). The RPC URL is on argv:
# forge script ignores ETH_RPC_URL, so on a shared machine anyone running ps can see an RPC URL with a key in it.
[ "$(cast chain-id --rpc-url "$SEPOLIA_RPC_URL")" = 11155111 ] || { echo "error: SEPOLIA_RPC_URL is not Sepolia (chain id 11155111)" >&2; exit 1; }

ADDRS=deployments/11155111.addresses.json
cd contracts
if [ "$DRY" = 1 ]; then
  # Deploy.s.sol writes the addresses file even in simulation; keep the real one (if any) untouched.
  [ ! -e "../$ADDRS" ] || cp "../$ADDRS" "../$ADDRS.bak"
  trap 'if [ -e "../$ADDRS.bak" ]; then mv "../$ADDRS.bak" "../$ADDRS"; else rm -f "../$ADDRS"; fi' EXIT
  forge script script/Deploy.s.sol --rpc-url "$SEPOLIA_RPC_URL"
  echo "dry run OK: nothing was sent. Seed was not simulated (needs the deployed contracts)."
  exit 0
fi

forge script script/Deploy.s.sol --rpc-url "$SEPOLIA_RPC_URL" --broadcast --verify --chain sepolia
forge script script/Seed.s.sol --rpc-url "$SEPOLIA_RPC_URL" --broadcast
cd ..

python3 scripts/export-deployments.py --chain sepolia
python3 scripts/export-deployments.py --check deployments/sepolia.json --require-all

python3 -I - <<'PY'
import json, re
d = json.load(open("deployments/sepolia.json"))
rows = ["| Contract | Địa chỉ (Etherscan, tab Code) |", "|---|---|"]
for name, c in d["contracts"].items():
    a = c["address"]
    rows.append(f"| {name} | [`{a}`](https://sepolia.etherscan.io/address/{a}#code) |")
rows.append(f"\nBlock deploy: {d['deployBlock']} · commit `{d['commit'][:7]}`")
p = "docs/report-assets/sepolia-links.md"
s = open(p, encoding="utf-8").read()
pat = re.compile(r"(<!-- contracts:start -->\n).*?(<!-- contracts:end -->)", re.S)
assert pat.search(s), "markers missing in " + p
open(p, "w", encoding="utf-8").write(pat.sub(lambda m: m[1] + "\n".join(rows) + "\n" + m[2], s))
print("updated", p)
PY
echo "Done. Check every contract shows Verified on Etherscan, then commit deployments/sepolia.json and the links file."
