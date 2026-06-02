import urllib.request
import json

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=30)
        return resp.read().decode('utf-8', errors='replace')
    except Exception as e:
        return f"Error: {e}"

print("="*60)
print("SEARCHING FOR RECENT BSC TOKEN LAUNCHES")
print("="*60)

# Try DEXScreener for recent BSC tokens
print("\n--- DexScreener Recent BSC Tokens ---")
try:
    url = "https://api.dexscreener.com/token-boosts/top/v1"
    data = fetch(url)
    tokens = json.loads(data)
    bsc_tokens = [t for t in tokens if t.get('chainId') == 'bsc']
    print(f"Found {len(bsc_tokens)} BSC tokens in top boosts")
    for t in bsc_tokens[:10]:
        print(f"  Token: {t.get('tokenAddress', 'N/A')}")
        print(f"  DEX: {t.get('dexId', 'N/A')}")
except Exception as e:
    print(f"Error: {e}")

# Try DexScreener latest pairs on BSC
print("\n--- DexScreener Latest BSC Pairs ---")
try:
    url = "https://api.dexscreener.com/latest/dex/search?q=bsc"
    data = fetch(url)
    result = json.loads(data)
    pairs = result.get("pairs", [])
    bsc_pairs = [p for p in pairs if p.get('chainId') == 'bsc']
    print(f"Found {len(bsc_pairs)} BSC pairs")
    for p in bsc_pairs[:10]:
        print(f"  {p.get('baseToken', {}).get('name', 'Unknown')} ({p.get('baseToken', {}).get('symbol', '?')})")
        print(f"    Address: {p.get('baseToken', {}).get('address', 'N/A')}")
        print(f"    Price: ${p.get('priceUsd', 'N/A')}")
        print(f"    Volume 24h: ${p.get('volume', {}).get('h24', 0):,.0f}")
        print(f"    Created: {p.get('pairCreatedAt', 'N/A')}")
except Exception as e:
    print(f"Error: {e}")

# Try GeckoTerminal for new BSC tokens
print("\n--- GeckoTerminal New BSC Tokens ---")
try:
    url = "https://api.geckoterminal.com/api/v2/networks/bsc/new_pools?page=1&sort=h24_volume_usd_liquidity_desc"
    data = fetch(url)
    result = json.loads(data)
    pools = result.get("data", [])
    print(f"Found {len(pools)} new BSC pools")
    for p in pools[:10]:
        attrs = p.get("attributes", {})
        name = attrs.get("name", "Unknown")
        addr = attrs.get("address", "N/A")
        created = attrs.get("pool_created_at", "N/A")
        vol = attrs.get("volume_usd", {}).get("h24", "N/A")
        print(f"  Pool: {name}")
        print(f"    Address: {addr}")
        print(f"    Created: {created}")
        print(f"    Volume 24h: ${vol}")
except Exception as e:
    print(f"Error: {e}")

