#!/usr/bin/env bash
# ============================================================
# BSC Target Pipeline
# ============================================================
# Shortlist target BSC DeFi yang valid untuk audit
#
# Usage:
#   ./bsc_target_pipeline.sh [min_tvl] [max_tvl] [limit]
#
# Defaults:
#   min_tvl = 200000
#   max_tvl = 3000000
#   limit   = 25
#
# Output:
#   artifacts/target_discovery/candidates.json
#   artifacts/target_discovery/candidates.md
#   artifacts/target_discovery/verified_contracts.csv (if API key set)
# ============================================================

set -euo pipefail

MIN_TVL="${1:-200000}"
MAX_TVL="${2:-3000000}"
LIMIT="${3:-25}"
CHAIN_ID="56"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${SCRIPT_DIR}/../artifacts/target_discovery"
mkdir -p "$OUT_DIR"

CANDIDATES_JSON="$OUT_DIR/candidates.json"
CANDIDATES_MD="$OUT_DIR/candidates.md"
VERIFIED_CSV="$OUT_DIR/verified_contracts.csv"

echo "============================================"
echo "  BSC Target Pipeline"
echo "  TVL: \$$(printf "%'d" $MIN_TVL) - \$$(printf "%'d" $MAX_TVL)"
echo "  Limit: $LIMIT"
echo "============================================"
echo ""

# ============================================================
# STEP 1: Pull data from DeFiLlama
# ============================================================
echo "[1/4] Fetching protocols from DeFiLlama..."

python3 - "$MIN_TVL" "$MAX_TVL" "$LIMIT" "$CANDIDATES_JSON" "$CANDIDATES_MD" <<'PYEOF'
import json
import sys
import urllib.request
from datetime import datetime, timezone

min_tvl = float(sys.argv[1])
max_tvl = float(sys.argv[2])
limit = int(sys.argv[3])
out_json = sys.argv[4]
out_md = sys.argv[5]

# Fetch protocols
url = "https://api.llama.fi/protocols"
try:
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
except Exception as e:
    print(f"Error fetching DeFiLlama: {e}")
    sys.exit(1)

print(f"Total protocols: {len(data)}")

# Priority categories (higher = more interesting for audit)
HIGH_PRIORITY = [
    "lending", "yield aggregator", "cdp", "derivatives",
    "options", "restaking", "liquid staking", "vault",
    "perpetuals", "structured"
]
MEDIUM_PRIORITY = [
    "dexs", "dex", "yield", "staking", "farm",
    "amm", "liquidity", "swap"
]

def extract_bsc_address(addr_raw):
    """Extract BSC address from DeFiLlama format"""
    if not addr_raw:
        return ""
    # Format: "bsc:0x..." or "0x..."
    if ":" in addr_raw:
        parts = addr_raw.split(":")
        if len(parts) >= 2 and parts[0].lower() in ("bsc", "binance"):
            return parts[1]
    elif addr_raw.startswith("0x") and len(addr_raw) == 42:
        return addr_raw
    return ""

def get_priority(category):
    """Get priority level for category"""
    cat_lower = category.lower()
    for p in HIGH_PRIORITY:
        if p in cat_lower:
            return 2
    for p in MEDIUM_PRIORITY:
        if p in cat_lower:
            return 1
    return 0

# Filter and rank
rows = []
for p in data:
    chains = p.get("chains", [])
    # Must be on BSC
    if "Binance" not in chains:
        continue

    tvl = p.get("tvl") or 0
    if not isinstance(tvl, (int, float)):
        continue
    if tvl < min_tvl or tvl > max_tvl:
        continue

    cat = p.get("category", "")
    pr = get_priority(cat)
    if pr == 0:
        continue

    audits = p.get("audits", "0")
    if str(audits) != "0":
        continue

    # Get change metrics
    change_1d = p.get("change_1d", 0) or 0
    change_7d = p.get("change_7d", 0) or 0

    rows.append({
        "name": p.get("name", ""),
        "slug": p.get("slug", ""),
        "url": p.get("url", ""),
        "category": cat,
        "tvl": tvl,
        "priority": pr,
        "audits": audits,
        "change_1d": change_1d,
        "change_7d": change_7d,
        "address_raw": p.get("address", ""),
        "address_bsc": extract_bsc_address(p.get("address", "")),
        "chains": chains,
    })

# Ranking: priority desc -> tvl desc -> positive growth desc
rows.sort(key=lambda x: (
    -x["priority"],
    -x["tvl"],
    -(x["change_7d"] if isinstance(x["change_7d"], (int, float)) else -9999),
))
rows = rows[:limit]

# Write JSON
with open(out_json, "w", encoding="utf-8") as f:
    json.dump({
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "min_tvl": min_tvl,
        "max_tvl": max_tvl,
        "limit": limit,
        "count": len(rows),
        "results": rows,
    }, f, ensure_ascii=False, indent=2)

# Write Markdown
with open(out_md, "w", encoding="utf-8") as f:
    f.write("# BSC Target Shortlist\n\n")
    f.write(f"Generated: {datetime.now(timezone.utc).isoformat()} UTC\n\n")
    f.write(f"Filter: TVL ${min_tvl:,.0f} - ${max_tvl:,.0f}, priority category only\n\n")
    f.write("| # | Pri | Name | TVL | Cat | Audits | 7d% | BSC Address |\n")
    f.write("|---:|:---:|---|---:|---|---:|---:|---|\n")
    for i, r in enumerate(rows, 1):
        pri = "H" if r["priority"] == 2 else "M"
        audits = r["audits"] if r["audits"] is not None else "-"
        c7 = r["change_7d"]
        c7s = f"{c7:.2f}" if isinstance(c7, (int, float)) else "-"
        addr = r["address_bsc"] or "N/A"
        f.write(f"| {i} | {pri} | {r['name']} | ${r['tvl']:,.0f} | {r['category']} | {audits} | {c7s} | {addr} |\n")

print(f"Shortlist saved: {out_json}")
print(f"Markdown saved: {out_md}")
print(f"Candidates: {len(rows)}")
PYEOF

# ============================================================
# STEP 2: Verify contract source on BSC
# ============================================================
echo ""
echo "[2/4] Verify contract source on BSC..."

if [[ -n "${ETHERSCAN_API_KEY:-}" ]]; then
  python3 - "$CANDIDATES_JSON" "$VERIFIED_CSV" "$ETHERSCAN_API_KEY" "$CHAIN_ID" <<'PYEOF'
import csv
import json
import sys
import urllib.parse
import urllib.request

cand_json, out_csv, api_key, chain_id = sys.argv[1:]

with open(cand_json, "r", encoding="utf-8") as f:
    items = json.load(f).get("results", [])

rows = []
for item in items:
    addr = item.get("address_bsc") or ""
    if not addr:
        rows.append({
            "name": item.get("name", ""),
            "slug": item.get("slug", ""),
            "address": "",
            "verified": "NO_ADDRESS",
            "contract_name": "",
            "is_proxy": "",
            "implementation": "",
            "note": "No BSC address in DefiLlama metadata",
        })
        continue

    q = urllib.parse.urlencode({
        "chainid": chain_id,
        "module": "contract",
        "action": "getsourcecode",
        "address": addr,
        "apikey": api_key,
    })
    url = f"https://api.etherscan.io/v2/api?{q}"

    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception as e:
        rows.append({
            "name": item.get("name", ""),
            "slug": item.get("slug", ""),
            "address": addr,
            "verified": "ERROR",
            "contract_name": "",
            "is_proxy": "",
            "implementation": "",
            "note": f"Request error: {e}",
        })
        continue

    result = (data.get("result") or [{}])[0]
    src = result.get("SourceCode") or ""
    verified = "YES" if src.strip() else "NO"

    rows.append({
        "name": item.get("name", ""),
        "slug": item.get("slug", ""),
        "address": addr,
        "verified": verified,
        "contract_name": result.get("ContractName", ""),
        "is_proxy": result.get("Proxy", ""),
        "implementation": result.get("Implementation", ""),
        "note": data.get("message", ""),
    })

with open(out_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "name", "slug", "address", "verified", "contract_name", "is_proxy", "implementation", "note"
    ])
    writer.writeheader()
    writer.writerows(rows)

ok = sum(1 for r in rows if r["verified"] == "YES")
print(f"Verified CSV saved: {out_csv}")
print(f"Verified contracts: {ok}/{len(rows)}")
PYEOF
else
  echo "ETHERSCAN_API_KEY not set. Skipping verification."
  echo "To enable: export ETHERSCAN_API_KEY='YOUR_KEY'"
fi

# ============================================================
# STEP 3: Display results
# ============================================================
echo ""
echo "[3/4] Results:"
echo ""
if [ -f "$CANDIDATES_MD" ]; then
    cat "$CANDIDATES_MD"
fi

# ============================================================
# STEP 4: Summary
# ============================================================
echo ""
echo "[4/4] Done"
echo ""
echo "Artifacts: $OUT_DIR"
echo "- candidates.json"
echo "- candidates.md"
if [ -f "$VERIFIED_CSV" ]; then
    echo "- verified_contracts.csv"
fi
echo ""
echo "Next: pilih target dari shortlist, jalankan pipeline audit:"
echo "  ./tools/pipeline.sh <target_name> <proxy_addr>"
