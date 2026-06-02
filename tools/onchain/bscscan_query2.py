import urllib.request
import json
import sys

API_KEY = open('.bscscan_key').read().strip()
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
print("APPROACH 1: Proxy - Get latest block")
print("="*60)
result = query(module="proxy", action="eth_getBlockByNumber", tag="latest", boolean="true")
print(f"Status: {result.get('status')}")
print(f"Message: {result.get('message')}")
r = result.get('result', '')
if isinstance(r, str) and len(r) > 10:
    print(f"Raw result (first 500 chars): {r[:500]}")
elif isinstance(r, dict):
    print(f"Block dict keys: {list(r.keys())}")
else:
    print(f"Result: {r}")

print("\n" + "="*60)
print("APPROACH 2: Token info - WBNB")
print("="*60)
result2 = query(module="token", action="tokeninfo", contractaddress="0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c", page=1, offset=5)
print(json.dumps(result2, indent=2)[:1000])

print("\n" + "="*60)
print("APPROACH 3: Gas oracle")
print("="*60)
result3 = query(module="gastracker", action="gasoracle")
print(json.dumps(result3, indent=2)[:500])

print("\n" + "="*60)
print("APPROACH 4: Get latest block number via proxy")
print("="*60)
result4 = query(module="proxy", action="eth_blockNumber")
print(json.dumps(result4, indent=2)[:500])

