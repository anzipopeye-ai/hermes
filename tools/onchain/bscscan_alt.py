import urllib.request
import json

def fetch(url, timeout=30):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=timeout)
        return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}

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

print("="*60)
print("APPROACH 1: BSC RPC - Get latest block & find contract creations")
print("="*60)
try:
    result = rpc_call("eth_blockNumber")
    block_hex = result.get("result", "0x0")
    block_num = int(block_hex, 16)
    print(f"Latest BSC block: {block_num}")
    
    # Get last few blocks
    for offset in range(3):
        bn = hex(block_num - offset)
        block_result = rpc_call("eth_getBlockByNumber", [bn, True])
        block = block_result.get("result", {})
        txs = block.get("transactions", [])
        creations = [t for t in txs if not t.get("to")]
        print(f"\nBlock #{block_num - offset}: {len(txs)} txs, {len(creations)} contract creations")
        for tx in creations[:5]:
            print(f"  From: {tx.get('from')}, Value: {int(tx.get('value', '0x0'), 16) / 1e18:.4f} BNB")
except Exception as e:
    print(f"RPC Error: {e}")

print("\n" + "="*60)
print("APPROACH 2: Blockscout API for BSC - Recent contracts")
print("="*60)
try:
    # Blockscout BSC API
    url = "https://api.bscscan.com/api?module=contract&action=getcontractcreation&contractaddresses=0x&apikey=9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
    # Actually, let's try the old bscscan API endpoints that might still work
    api_key = "9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
    
    # Try getting a known recent contract's info
    test_url = f"https://api.bscscan.com/api?module=contract&action=getabi&address=0x0E09FaBB73Bd3Ade0a17ECC321fD13a19e81cE82&apikey={api_key}"
    result = fetch(test_url)
    print(f"BSCScan contract ABI test: {result.get('status')} - {result.get('message')}")
    if result.get('result') and len(str(result.get('result'))) > 50:
        print(f"  ABI available: {str(result.get('result'))[:200]}...")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*60)
print("APPROACH 3: Blockscout BSC Mainnet API")
print("="*60)
try:
    # Blockscout instance for BSC
    url = "https://bsc.blockscout.com/api/v2/addresses?filter=smart-contracts&sort=desc&order=desc"
    result = fetch(url)
    if isinstance(result, dict) and 'items' in result:
        items = result['items']
        print(f"Found {len(items)} recently verified contracts")
        for item in items[:10]:
            name = item.get('name', 'Unknown')
            addr = item.get('hash', 'N/A')
            tx_count = item.get('coin_balance', 'N/A')
            print(f"  Name: {name}, Address: {addr}")
    else:
        print(f"Response: {str(result)[:500]}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*60)
print("APPROACH 4: Get recent token transfers via BSC RPC")
print("="*60)
try:
    # Get logs for recent blocks (ERC20 Transfer events)
    # Transfer event signature: 0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef
    result = rpc_call("eth_getBlockByNumber", [hex(block_num), True])
    block = result.get("result", {})
    ts = block.get("timestamp", "0x0")
    print(f"Latest block timestamp: {int(ts, 16)}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*60)
print("APPROACH 5: Try BSCScan website scraping for new contracts")
print("="*60)
try:
    # BSCScan recently verified contracts page
    url = "https://api.bscscan.com/api?module=contract&action=getcontractcreation&contractaddresses=0x0E09FaBB73Bd3Ade0a17ECC321fD13a19e81cE82,0x55d398326f99059fF775485246999027B3197955,0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c&apikey=9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
    result = fetch(url)
    print(f"Contract creation info: {json.dumps(result, indent=2)[:800]}")
except Exception as e:
    print(f"Error: {e}")

