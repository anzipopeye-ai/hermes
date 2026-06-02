import urllib.request
import json
import hashlib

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

def get_receipt(tx_hash):
    result = rpc_call("eth_getTransactionReceipt", [tx_hash])
    return result.get("result", {})

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=30)
        return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}

print("="*60)
print("SCANNING 50 RECENT BLOCKS FOR CONTRACT CREATIONS")
print("="*60)

# Get current block
result = rpc_call("eth_blockNumber")
block_num = int(result["result"], 16)
print(f"Starting from block {block_num}")

contract_creations = []
for offset in range(50):
    bn = hex(block_num - offset)
    block_result = rpc_call("eth_getBlockByNumber", [bn, True])
    block = block_result.get("result", {})
    txs = block.get("transactions", [])
    
    for tx in txs:
        if not tx.get("to"):
            # Contract creation - get receipt to find contract address
            receipt = get_receipt(tx["hash"])
            if receipt and receipt.get("contractAddress"):
                addr = receipt["contractAddress"]
                value = int(tx.get("value", "0x0"), 16) / 1e18
                gas_used = int(receipt.get("gasUsed", "0x0"), 16)
                
                # Get contract bytecode size
                code = get_code(addr)
                code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
                
                if code_size > 100:  # Only non-trivial contracts
                    contract_creations.append({
                        "address": addr,
                        "tx_hash": tx["hash"],
                        "from": tx["from"],
                        "value_bnb": value,
                        "gas_used": gas_used,
                        "code_size": code_size,
                        "block": block_num - offset
                    })

print(f"\nFound {len(contract_creations)} non-trivial contract creations in last 50 blocks")

for i, c in enumerate(contract_creations):
    print(f"\n{'='*60}")
    print(f"CONTRACT {i+1}")
    print(f"{'='*60}")
    print(f"  Address: {c['address']}")
    print(f"  Creator: {c['from']}")
    print(f"  TX Hash: {c['tx_hash']}")
    print(f"  Value: {c['value_bnb']:.6f} BNB")
    print(f"  Gas Used: {c['gas_used']}")
    print(f"  Code Size: {c['code_size']} bytes")
    print(f"  Block: {c['block']}")
    print(f"  BSCScan: https://bscscan.com/address/{c['address']}")

