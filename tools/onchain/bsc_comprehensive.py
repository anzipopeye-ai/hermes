import urllib.request
import json
import time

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

def get_receipt(tx_hash):
    result = rpc_call("eth_getTransactionReceipt", [tx_hash])
    return result.get("result", {})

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

# Get current block
result = rpc_call("eth_blockNumber")
block_num = int(result["result"], 16)
print(f"Current BSC block: {block_num}")

print("\n" + "="*60)
print("PART 1: SCANNING 200 BLOCKS FOR CONTRACT CREATIONS")
print("="*60)

contract_creations = []
high_value_txs = []
token_transfers = []

TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

for offset in range(200):
    bn = hex(block_num - offset)
    block_result = rpc_call("eth_getBlockByNumber", [bn, True])
    block = block_result.get("result", {})
    txs = block.get("transactions", [])
    block_ts = int(block.get("timestamp", "0x0"), 16)
    
    for tx in txs:
        value = int(tx.get("value", "0x0"), 16) / 1e18
        
        # Track high-value txs (> 10 BNB)
        if value > 10:
            high_value_txs.append({
                "hash": tx["hash"],
                "from": tx["from"],
                "to": tx.get("to", "CONTRACT CREATION"),
                "value_bnb": value,
                "block": block_num - offset
            })
        
        # Contract creation
        if not tx.get("to"):
            receipt = get_receipt(tx["hash"])
            if receipt and receipt.get("contractAddress"):
                addr = receipt["contractAddress"]
                code = get_code(addr)
                code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
                
                if code_size > 100:
                    # Check for common patterns in bytecode
                    code_lower = code.lower()
                    has_erc20 = "a9059cbb" in code_lower or "transfer" in code_lower
                    has_proxy = "363d3d373d3d3d363d73" in code_lower  # EIP-1167 minimal proxy
                    has_uniswap = "38ed17b9" in code_lower or "7ff36ab5" in code_lower
                    
                    contract_creations.append({
                        "address": addr,
                        "tx_hash": tx["hash"],
                        "from": tx["from"],
                        "value_bnb": value,
                        "gas_used": int(receipt.get("gasUsed", "0x0"), 16),
                        "code_size": code_size,
                        "block": block_num - offset,
                        "timestamp": block_ts,
                        "has_erc20": has_erc20,
                        "has_proxy": has_proxy,
                        "has_uniswap": has_uniswap,
                        "bytecode_start": code[:200]
                    })
    
    if offset % 50 == 0:
        print(f"  Scanned {offset}/200 blocks...")

print(f"\nResults:")
print(f"  Contract creations found: {len(contract_creations)}")
print(f"  High-value txs (>10 BNB): {len(high_value_txs)}")

print("\n" + "="*60)
print("CONTRACT CREATIONS (sorted by code size)")
print("="*60)
contract_creations.sort(key=lambda x: x["code_size"], reverse=True)
for i, c in enumerate(contract_creations):
    print(f"\n--- Contract {i+1} ---")
    print(f"  Address:  {c['address']}")
    print(f"  Creator:  {c['from']}")
    print(f"  TX Hash:  {c['tx_hash']}")
    print(f"  Value:    {c['value_bnb']:.6f} BNB")
    print(f"  Gas:      {c['gas_used']}")
    print(f"  Size:     {c['code_size']} bytes")
    print(f"  Block:    {c['block']}")
    features = []
    if c["has_erc20"]: features.append("ERC20-like")
    if c["has_proxy"]: features.append("Proxy/EIP-1167")
    if c["has_uniswap"]: features.append("Uniswap-like")
    if features:
        print(f"  Features: {', '.join(features)}")
    print(f"  Link:     https://bscscan.com/address/{c['address']}")

if high_value_txs:
    print("\n" + "="*60)
    print("HIGH-VALUE TRANSACTIONS (> 10 BNB)")
    print("="*60)
    high_value_txs.sort(key=lambda x: x["value_bnb"], reverse=True)
    for tx in high_value_txs[:20]:
        print(f"  {tx['value_bnb']:.2f} BNB | {tx['from'][:20]}... -> {str(tx['to'])[:20]}... | Block {tx['block']}")

