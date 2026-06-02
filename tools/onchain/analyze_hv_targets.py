import urllib.request
import json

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

def get_balance(address):
    result = rpc_call("eth_getBalance", [address, "latest"])
    return int(result.get("result", "0x0"), 16)

# High-value tx targets
targets = [
    {"addr": "0xa56d0291d2ce3fe9f3", "label": "62.94 BNB receiver"},
    {"addr": "0xc998e73d891fb57fbd", "label": "22.28 BNB receiver"},
    {"addr": "0x7956a9efa5e963d948", "label": "21.45 BNB sender/22.28 receiver"},
    {"addr": "0x97a04f92642a6a2ac7", "label": "17.14 BNB receiver"},
    {"addr": "0x924ec2de1cc16e233b", "label": "11.76 BNB receiver"},
]

# The addresses above are truncated - let me get full addresses from blocks
result = rpc_call("eth_blockNumber")
block_num = int(result["result"], 16)

print("="*60)
print("ANALYZING HIGH-VALUE TX TARGETS (full addresses)")
print("="*60)

for offset in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 50, 100, 145, 150]:
    bn = hex(block_num - offset)
    block_result = rpc_call("eth_getBlockByNumber", [bn, True])
    block = block_result.get("result", {})
    txs = block.get("transactions", [])
    
    for tx in txs:
        value = int(tx.get("value", "0x0"), 16) / 1e18
        if value > 10:
            to_addr = tx.get("to", "CONTRACT_CREATION")
            if to_addr and to_addr != "CONTRACT_CREATION":
                code = get_code(to_addr)
                code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
                balance = get_balance(to_addr)
                
                code_lower = code.lower() if code else ""
                features = []
                if "a9059cbb" in code_lower: features.append("ERC20")
                if "38ed17b9" in code_lower: features.append("UniswapV2")
                if "363d3d373d3d3d363d73" in code_lower: features.append("Proxy")
                if "8da5cb5b" in code_lower: features.append("Ownable")
                
                print(f"\n  TX: {tx['hash']}")
                print(f"  To: {to_addr}")
                print(f"  Value: {value:.2f} BNB")
                print(f"  Code size: {code_size} bytes")
                print(f"  Balance: {balance/1e18:.6f} BNB")
                if features:
                    print(f"  Features: {', '.join(features)}")
                print(f"  Link: https://bscscan.com/address/{to_addr}")

# Also look for some well-known DeFi protocols on BSC
print("\n\n" + "="*60)
print("CHECKING WELL-KNOWN BSC DEFI CONTRACTS")
print("="*60)

known_contracts = [
    {"addr": "0x0E09FaBB73Bd3Ade0a17ECC321fD13a19e81cE82", "name": "Cake Token (PancakeSwap)"},
    {"addr": "0x10ED43C718714eb63d5aA57B78B54704E256024E", "name": "PancakeSwap Router V2"},
    {"addr": "0xcA143Ce32Fe78f1f7019d7d551a6402fC5350c73", "name": "PancakeSwap Factory V2"},
    {"addr": "0x55d398326f99059fF775485246999027B3197955", "name": "USDT (BSC)"},
    {"addr": "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d", "name": "USDC (BSC)"},
    {"addr": "0x7130d2A12B9BCbFAef48b4980983A898210ED98", "name": "BTCB (Binance-Peg BTC)"},
    {"addr": "0x2170Ed0880ac9A755fd29B2688956BD959F933F8", "name": "ETH (BSC)"},
    {"addr": "0x9843caE06de42399dAc04920Ca42E0a6A603a3C6", "name": "Nuls Token"},
    {"addr": "0x1AF3F329e8BE154074D8769D1FFa4eE058B1DBc3", "name": "DAI (BSC)"},
]

for c in known_contracts:
    code = get_code(c["addr"])
    code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
    balance = get_balance(c["addr"])
    
    code_lower = code.lower() if code else ""
    features = []
    if "a9059cbb" in code_lower: features.append("ERC20")
    if "095ea7b3" in code_lower: features.append("approve")
    if "70a08231" in code_lower: features.append("balanceOf")
    if "38ed17b9" in code_lower: features.append("UniswapV2")
    if "8da5cb5b" in code_lower: features.append("Ownable")
    
    print(f"\n  {c['name']}")
    print(f"  Address: {c['addr']}")
    print(f"  Code size: {code_size} bytes")
    print(f"  Balance: {balance/1e18:.6f} BNB")
    if features:
        print(f"  Features: {', '.join(features)}")

