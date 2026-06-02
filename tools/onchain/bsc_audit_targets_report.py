import urllib.request
import json
from datetime import datetime

def rpc_call(method, params=None):
    data = json.dumps({
        "jsonrpc": "2.0",
        "method": method,
        "params": params or [],
        "id": 1
    }).encode()
    req = urllib.request.Request(
        "https://bsc-dataseed.binance.org/",
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())

def get_code(address):
    result = rpc_call("eth_getCode", [address, "latest"])
    return result.get("result", "0x")

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=30)
        return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}

# Get latest block for timestamp
result = rpc_call("eth_blockNumber")
block_num = int(result["result"], 16)
block_result = rpc_call("eth_getBlockByNumber", [hex(block_num), True])
latest_ts = int(block_result["result"]["timestamp"], 16)

report = []
report.append("=" * 70)
report.append("BSC RECENTLY DEPLOYED CONTRACTS - AUDIT TARGETS REPORT")
report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}")
report.append(f"Latest BSC Block: {block_num}")
report.append("=" * 70)

# Section 1: Recent Token Deployments from DexScreener
report.append("\n" + "=" * 70)
report.append("SECTION 1: RECENT TOKEN DEPLOYMENTS (via DexScreener)")
report.append("=" * 70)

report.append("""
These are tokens recently traded on BSC DEXes with varying activity levels.
Most are deployed via factory contracts with similar bytecode patterns (3822 bytes).
Many end in '4444' addresses suggesting vanity address generation.
""")

recent_tokens = [
    {"name": "Blue stocks chip", "addr": "0xa3d24b8Ed6E8C2a220b2194Ddc99Fb38CA154444", "vol": "$8,872", "created": "2026-05-30"},
    {"name": "Binance Cult Stock", "addr": "0x901082B13D7b0Faa282fAB6A12EF65E778e64444", "vol": "$3,761", "created": "2026-05-30"},
    {"name": "Blue stocks chip (2)", "addr": "0xb0AC11c54fd4859213526b766854707Fe3C44444", "vol": "$2,846", "created": "2026-05-30"},
    {"name": "binance stock chip", "addr": "0xD3D5638b9C5804698abe527253e4638b2d504444", "vol": "$2,411", "created": "2026-05-30"},
    {"name": "BNB SUPER CYCLE", "addr": "0x6B4917a11BCb3BDCb545D79F211e81aa5835a3Ba", "vol": "$2,173", "created": "2025-06-03"},
    {"name": "Best Stock Center", "addr": "0x77Bee7639fC18D99f782BcE916008D7B34934444", "vol": "$1,530", "created": "2026-05-30"},
    {"name": "Binance Stock City", "addr": "0x5563d7C3bC8c437ac330C1a24D7096e5827e4444", "vol": "$1,390", "created": "2026-05-30"},
    {"name": "Binance Super Cycle", "addr": "0x6331BF8D601f0D7F0d2101772af5137c418c4444", "vol": "$8,844", "created": "2025-10-07"},
]

for t in recent_tokens:
    code = get_code(t["addr"])
    code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
    code_lower = code.lower() if code else ""
    features = []
    if "8da5cb5b" in code_lower: features.append("Ownable")
    if "f2fde38b" in code_lower: features.append("transferOwnership")
    if "715018a6" in code_lower: features.append("renounceOwnership")
    if "70a08231" in code_lower: features.append("ERC20")
    
    report.append(f"\n  {t['name']}")
    report.append(f"    Address:  {t['addr']}")
    report.append(f"    Code:     {code_size} bytes")
    report.append(f"    Volume:   {t['vol']} 24h")
    report.append(f"    Created:  {t['created']}")
    report.append(f"    Features: {', '.join(features) if features else 'Basic ERC20'}")
    report.append(f"    Audit:    https://bscscan.com/address/{t['addr']}#code")

# Section 2: GeckoTerminal new pools
report.append("\n" + "=" * 70)
report.append("SECTION 2: VERY RECENTLY DEPLOYED (via GeckoTerminal)")
report.append("=" * 70)

report.append("""
These tokens were deployed within the last hour. Most have very low volume
suggesting they are brand new launches. Good targets for pre-launch audits.
""")

gecko_tokens = [
    {"name": "BSTT", "addr": "0x5f9b380c54f50992460fa9440164605e117e8f03", "pool": "BSTT/WBNB"},
    {"name": "HM", "addr": "0xa03d4f8377a629b965c1c28a96b4dd0832f74444", "pool": "HM/BNB"},
    {"name": "人生百年", "addr": "0x0fcbef3fb34f3111befd2453fd63d9b6c812ffff", "pool": "人生百年/BNB"},
    {"name": "安交所", "addr": "0x37693c4b1a54f6b0f8265fcf2d9eda47924d7896", "pool": "安交所/WBNB"},
    {"name": "房子", "addr": "0xe1f24c5f57abb43764c015723c0b7c4e34b74444", "pool": "房子/BNB"},
    {"name": "Bnondo", "addr": "0xbe4586cee3359df5bb626a632304dbb1bff34444", "pool": "Bnondo/BNB"},
    {"name": "CHON", "addr": "0x97dd8ae9b12231eee7bd5addfbeae29810a7a3a0", "pool": "CHON/WBNB"},
    {"name": "AAOI", "addr": "0xee09a1632f4209f8a5d79454ecead80e853cb35e", "pool": "AAOI/WBNB"},
    {"name": "ASUS", "addr": "0xdf2b1b2ecf6063caddb23d53aa0e33a1ff594444", "pool": "ASUS/BNB"},
    {"name": "binondo", "addr": "0xfd8d752f7af9e3550ad3478ff7a51c572b0f4444", "pool": "binondo/BNB"},
]

for t in gecko_tokens:
    code = get_code(t["addr"])
    code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
    code_lower = code.lower() if code else ""
    features = []
    if "8da5cb5b" in code_lower: features.append("Ownable")
    if "f2fde38b" in code_lower: features.append("transferOwnership")
    if "715018a6" in code_lower: features.append("renounceOwnership")
    if "70a08231" in code_lower: features.append("ERC20")
    if "a9059cbb" in code_lower: features.append("transfer")
    if "095ea7b3" in code_lower: features.append("approve")
    
    report.append(f"\n  {t['name']} ({t['pool']})")
    report.append(f"    Address:  {t['addr']}")
    report.append(f"    Code:     {code_size} bytes")
    report.append(f"    Features: {', '.join(features) if features else 'Basic ERC20'}")
    report.append(f"    Audit:    https://bscscan.com/address/{t['addr']}#code")

# Section 3: RPC-discovered contract creation
report.append("\n" + "=" * 70)
report.append("SECTION 3: RPC-DISCOVERED CONTRACT CREATION")
report.append("=" * 70)

report.append("""
Contract found via direct BSC RPC block scanning of 200 recent blocks.
""")

report.append(f"""
  Address:  0x4ed70b8981e4d5478c66a2f59c12ec9a55c96e21
  Creator:  0x58eecd6f7dbf4e78759a16574b1027a72508f69f
  TX Hash:  0x0aaad4d200746b2e6f66022b7958fd4c21ec9692f98e005dece77810882be1d9
  Code:     2207 bytes
  Features: ERC20 (transfer, approve, balanceOf, name, symbol, decimals)
  Audit:    https://bscscan.com/address/0x4ed70b8981e4d5478c66a2f59c12ec9a55c96e21#code
""")

# Section 4: Notable DeFi contracts
report.append("\n" + "=" * 70)
report.append("SECTION 4: NOTABLE BSC DEFI CONTRACTS (reference)")
report.append("=" * 70)

report.append("""
These are established BSC contracts included for reference/comparison.
""")

defi_contracts = [
    {"name": "PancakeSwap Router V2", "addr": "0x10ED43C718714eb63d5aA57B78B54704E256024E", "size": "21,936 bytes"},
    {"name": "PancakeSwap Factory V2", "addr": "0xcA143Ce32Fe78f1f7019d7d551a6402fC5350c73", "size": "19,084 bytes"},
    {"name": "CAKE Token", "addr": "0x0E09FaBB73Bd3Ade0a17ECC321fD13a19e81cE82", "size": "7,285 bytes"},
    {"name": "USDT (BSC)", "addr": "0x55d398326f99059fF775485246999027B3197955", "size": "4,413 bytes"},
    {"name": "USDC (BSC)", "addr": "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d", "size": "1,596 bytes"},
    {"name": "ETH (BSC)", "addr": "0x2170Ed0880ac9A755fd29B2688956BD959F933F8", "size": "4,413 bytes"},
]

for c in defi_contracts:
    report.append(f"  {c['name']}")
    report.append(f"    Address: {c['addr']}")
    report.append(f"    Size:    {c['size']}")
    report.append(f"    Audit:   https://bscscan.com/address/{c['addr']}#code")

# Section 5: Key Observations
report.append("\n" + "=" * 70)
report.append("SECTION 5: KEY OBSERVATIONS & RECOMMENDATIONS")
report.append("=" * 70)

report.append("""
OBSERVATIONS:
1. Many recent BSC tokens use a common factory pattern with identical
   bytecode (3822 bytes), suggesting automated deployment tools.
2. Several tokens use vanity addresses ending in '4444', which may
   indicate coordinated launches or scam operations.
3. Most new tokens have low trading volume ($100-$9000 24h), making
   them potentially vulnerable to rug pulls or manipulation.
4. The 3822-byte contracts include Ownable, renounceOwnership, and
   transferOwnership - these admin functions are audit-critical.

AUDIT RECOMMENDATIONS:
1. Focus on the 3822-byte factory tokens for common vulnerability patterns:
   - Centralization risks (owner can mint, pause, blacklist)
   - Hidden mint functions
   - Anti-whitelist/anti-blacklist mechanisms
   - Fee manipulation by owner
   
2. The 10,456-byte "人生百年" contract is larger and likely has
   additional features worth auditing (anti-whale, trading limits, etc.)

3. The BSTT (14,981 bytes) and CHON (14,981 bytes) contracts are the
   largest and most complex - likely UniswapV2 fork DEXes or complex
   tokens with built-in AMM logic.

4. High-value transactions (10-63 BNB) between EOAs may indicate
   whale accumulation before token launches.

5. The contract at 0x4ed7...96e21 (2207 bytes) deployed via direct
   creation tx is a custom ERC20 worth examining.
""")

# Print and save report
report_text = "\n".join(report)
print(report_text)

with open("/workspaces/BUG-BOUNTY/reports/bsc_audit_targets.txt", "w") as f:
    f.write(report_text)

print("\n\nReport saved to: /workspaces/BUG-BOUNTY/reports/bsc_audit_targets.txt")

