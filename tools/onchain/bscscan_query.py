import urllib.request
import json
import sys

API_KEY = open('/workspaces/BUG-BOUNTY/.bscscan_key').read().strip()
BASE = "https://api.etherscan.io/v2/api"

def query(**params):
    params['apikey'] = API_KEY
    params['chainid'] = '56'
    qs = '&'.join(f"{k}={v}" for k, v in params.items())
    url = f"{BASE}?{qs}"
    print(f"\nQuerying: {url}\n")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=30)
        data = json.loads(resp.read())
        return data
    except Exception as e:
        return {"error": str(e)}

print("="*60)
print("APPROACH 1: Proxy - Get latest block with transactions")
print("="*60)
result = query(module="proxy", action="eth_getBlockByNumber", tag="latest", boolean="true")
if 'result' in result and result['result']:
    block = result['result']
    if isinstance(block, dict):
        print(f"Latest block number: {int(block.get('number','0'), 16)}")
        print(f"Timestamp: {block.get('timestamp')}")
        txs = block.get('transactions', [])
        print(f"Transactions in block: {len(txs)}")
        contract_creations = []
        for tx in txs:
            if tx.get('to') is None or tx.get('to') == '':
                contract_creations.append(tx)
        print(f"Contract creation txs: {len(contract_creations)}")
        for i, tx in enumerate(contract_creations[:10]):
            print(f"  Creation tx {i+1}: from={tx.get('from')}, value={tx.get('value')}")
    else:
        print(f"Block result is not a dict: {type(block)}")
else:
    print(f"Error or empty: {result}")

print("\n" + "="*60)
print("APPROACH 2: Token listing - get recent tokens")
print("="*60)
result2 = query(module="token", action="tokenlist", address="0x0000000000000000000000000000000000001004", page=1, offset=10, sort="desc")
print(f"Status: {result2.get('status')}")
print(f"Message: {result2.get('message')}")
if result2.get('result') and isinstance(result2['result'], list):
    for t in result2['result'][:5]:
        print(f"  Token: {t}")

print("\n" + "="*60)
print("APPROACH 3: Etherscan gas/tracker")
print("="*60)
result3 = query(module="gastracker", action="gasoracle")
print(f"Result: {result3}")

print("\n" + "="*60)
print("APPROACH 4: Proxy - get recent blocks")
print("="*60)
for block_num_offset in range(5):
    result4 = query(module="proxy", action="eth_getBlockByNumber", tag="latest", boolean="true")
    if 'result' in result4 and result4['result']:
        block = result4['result']
        if isinstance(block, dict):
            bn = int(block.get('number', '0x0'), 16)
            print(f"\nBlock #{bn} (timestamp={block.get('timestamp')})")
            txs = block.get('transactions', [])
            creations = [t for t in txs if not t.get('to')]
            print(f"  Total txs: {len(txs)}, Contract creations: {len(creations)}")
            for tx in creations[:5]:
                print(f"  From: {tx.get('from')}, Value: {tx.get('value')}")
        else:
            print(f"Block result is not a dict: {type(block)}")
    break

