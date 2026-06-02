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

def get_storage(address, slot):
    result = rpc_call("eth_getStorageAt", [address, hex(slot), "latest"])
    return result.get("result", "0x0")

# Interesting contracts from DexScreener/GeckoTerminal analysis
contracts = [
    {"address": "0x4ed70b8981e4d5478c66a2f59c12ec9a55c96e21", "name": "From RPC scan (2207 bytes)", "source": "rpc"},
    {"address": "0x6331BF8D601f0D7F0d2101772af5137c418c4444", "name": "Binance Super Cycle (BSC)", "source": "dexscreener"},
    {"address": "0x6B4917a11BCb3BDCb545D79F211e81aa5835a3Ba", "name": "BNB SUPER CYCLE (BSC)", "source": "dexscreener"},
    {"address": "0xa3d24b8Ed6E8C2a220b2194Ddc99Fb38CA154444", "name": "Blue stocks chip", "source": "dexscreener"},
    {"address": "0x901082B13D7b0Faa282fAB6A12EF65E778e64444", "name": "Binance Cult Stock", "source": "dexscreener"},
    {"address": "0xb0AC11c54fd4859213526b766854707Fe3C44444", "name": "Blue stocks chip (2)", "source": "dexscreener"},
    {"address": "0x5f9b380c54f50992460fa9440164605e117e8f03", "name": "BSTT/WBNB pool token", "source": "gecko"},
    {"address": "0xa03d4f8377a629b965c1c28a96b4dd0832f74444", "name": "HM token", "source": "gecko"},
    {"address": "0x0fcbef3fb34f3111befd2453fd63d9b6c812ffff", "name": "人生百年 (Chinese token)", "source": "gecko"},
    {"address": "0xbe4586cee3359df5bb626a632304dbb1bff34444", "name": "Bnondo", "source": "gecko"},
    {"address": "0x97dd8ae9b12231eee7bd5addfbeae29810a7a3a0", "name": "CHON/WBNB", "source": "gecko"},
]

print("="*60)
print("DETAILED CONTRACT ANALYSIS")
print("="*60)

for i, c in enumerate(contracts):
    addr = c["address"]
    print(f"\n{'='*60}")
    print(f"CONTRACT {i+1}: {c['name']}")
    print(f"Address: {addr}")
    print(f"Source: {c['source']}")
    print(f"{'='*60}")
    
    # Get bytecode
    code = get_code(addr)
    code_size = (len(code) - 2) // 2 if code and code != "0x" else 0
    code_lower = code.lower() if code else ""
    
    print(f"  Code size: {code_size} bytes")
    
    if code_size == 0:
        print(f"  Status: NO CODE (EOA or destroyed)")
        continue
    
    # Detect contract type
    features = []
    if "a9059cbb" in code_lower:
        features.append("ERC20 (transfer)")
    if "095ea7b3" in code_lower:
        features.append("ERC20 (approve)")
    if "70a08231" in code_lower:
        features.append("ERC20 (balanceOf)")
    if "363d3d373d3d3d363d73" in code_lower:
        features.append("EIP-1167 Minimal Proxy")
    if "38ed17b9" in code_lower:
        features.append("SwapExactTokensForTokens (Uniswap V2)")
    if "7ff36ab5" in code_lower:
        features.append("SwapETHForExactTokens")
    if "1694505e" in code_lower:
        features.append("UniswapV2Router")
    if "ffec0654" in code_lower:
        features.append("UniswapV2Factory")
    if "4659a498" in code_lower:
        features.append("Ownable")
    if "8da5cb5b" in code_lower:
        features.append("owner()")
    if "715018a6" in code_lower:
        features.append("renounceOwnership")
    if "f2fde38b" in code_lower:
        features.append("transferOwnership")
    if "313ce567" in code_lower:
        features.append("ERC20 (decimals)")
    if "06fdde03" in code_lower:
        features.append("ERC20 (name)")
    if "95d89b41" in code_lower:
        features.append("ERC20 (symbol)")
    if "a457c2d7" in code_lower:
        features.append("decreaseAllowance")
    if "39509351" in code_lower:
        features.append("increaseAllowance")
    if "d53913b3" in code_lower:
        features.append("ERC721")
    if "6352211e" in code_lower:
        features.append("ERC721 (tokenOfOwnerByIndex)")
    if "75beef" in code_lower or "onlyowner" in code_lower.lower():
        features.append("Access Control")
    if "pancake" in code_lower:
        features.append("PancakeSwap related")
    if "uniswap" in code_lower:
        features.append("Uniswap related")
    
    if features:
        print(f"  Detected features: {', '.join(features)}")
    
    # Check for suspicious patterns
    suspicious = []
    if "selfdestruct" in code_lower or "ff" == code_lower[-2:]:
        suspicious.append("Contains SELFDESTRUCT")
    if code_size < 200 and code_size > 0:
        suspicious.append("Very small contract (potential proxy)")
    if "363d3d373d3d3d363d73" in code_lower:
        suspicious.append("Minimal proxy pattern - delegates all logic")
    
    if suspicious:
        print(f"  SUSPICIOUS: {', '.join(suspicious)}")
    
    # Get storage slots for token info
    if "70a08231" in code_lower:  # ERC20-like
        try:
            # Try to read totalSupply from slot 0 or common locations
            for slot in [0, 1, 2, 3]:
                val = get_storage(addr, slot)
                if val != "0x0" and val != "0x0000000000000000000000000000000000000000000000000000000000000000":
                    print(f"  Storage slot {slot}: {val}")
        except:
            pass
    
    balance = get_balance(addr)
    print(f"  Balance: {balance / 1e18:.6f} BNB")
    print(f"  BSCScan: https://bscscan.com/address/{addr}")
    
    # Print first 300 chars of bytecode for reference
    print(f"  Bytecode start: {code[:300]}...")

