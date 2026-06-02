#!/usr/bin/env python3
"""
Testnet Block Scanner
Scans recent blocks for active contract interactions.
Finds the most active contracts and categorizes them.
"""

import json
import subprocess
import sys
import os
from collections import defaultdict
from datetime import datetime

# Config
RPC = os.environ.get("SEPOLIA_RPC", "https://ethereum-sepolia-rpc.publicnode.com")
CHAIN = os.environ.get("CHAIN", "sepolia")

def cast_cmd(args, rpc=None):
    """Run cast command and return output"""
    cmd = ["cast"] + args + ["--rpc-url", rpc or RPC]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.stdout.strip()
    except Exception as e:
        return None

def get_block_txs(block_num):
    """Get all transactions from a block"""
    data = cast_cmd(["block", str(block_num), "--json"])
    if not data:
        return []
    try:
        block = json.loads(data)
        txs = block.get("transactions", [])
        
        # If transactions are hashes (not full objects), fetch each one
        result = []
        for tx in txs:
            if isinstance(tx, str):
                # It's a hash, fetch the full transaction
                tx_data = cast_cmd(["tx", tx, "--json"])
                if tx_data:
                    try:
                        result.append(json.loads(tx_data))
                    except:
                        pass
            elif isinstance(tx, dict):
                result.append(tx)
        
        return result
    except:
        return []

def is_contract(address):
    """Check if address is a contract"""
    if not address:
        return False
    code = cast_cmd(["code", address])
    return code and code != "0x" and len(code) > 10

def decode_selector(selector):
    """Try to decode function selector using 4byte.directory"""
    result = cast_cmd(["4byte", selector])
    if result:
        return result.split("\n")[0]
    return "unknown"

def scan_blocks(start_block, num_blocks=10):
    """Scan blocks for contract interactions"""
    contracts = defaultdict(lambda: {
        "calls": 0,
        "functions": defaultdict(int),
        "callers": set(),
        "value_total": 0,
        "first_seen": None,
        "last_seen": None,
    })
    
    print(f"Scanning {num_blocks} blocks from {start_block}...")
    
    for i in range(num_blocks):
        block_num = start_block - i
        txs = get_block_txs(block_num)
        
        for tx in txs:
            to = tx.get("to")
            inp = tx.get("input", "0x")
            value = int(tx.get("value", "0"), 16) if isinstance(tx.get("value"), str) else tx.get("value", 0)
            from_addr = tx.get("from")
            
            if not to or not inp or len(inp) < 10:
                continue
            
            # Contract call (has calldata)
            if len(inp) > 10 and inp[:2] == "0x":
                selector = inp[:10]
                contracts[to]["calls"] += 1
                contracts[to]["functions"][selector] += 1
                contracts[to]["callers"].add(from_addr)
                contracts[to]["value_total"] += value
                contracts[to]["last_seen"] = block_num
                if not contracts[to]["first_seen"]:
                    contracts[to]["first_seen"] = block_num
        
        if (i + 1) % 5 == 0:
            print(f"  Scanned {i + 1}/{num_blocks} blocks...")
    
    return contracts

def filter_contracts(contracts, min_calls=2, require_code=True):
    """Filter and enrich contract data"""
    results = []
    
    for addr, data in contracts.items():
        if data["calls"] < min_calls:
            continue
        
        if require_code and not is_contract(addr):
            continue
        
        # Decode top functions
        top_funcs = sorted(data["functions"].items(), key=lambda x: -x[1])[:5]
        decoded = []
        for sel, count in top_funcs:
            name = decode_selector(sel)
            decoded.append({"selector": sel, "name": name, "count": count})
        
        results.append({
            "address": addr,
            "chain": CHAIN,
            "total_calls": data["calls"],
            "unique_callers": len(data["callers"]),
            "value_total_wei": data["value_total"],
            "value_total_eth": data["value_total"] / 1e18,
            "top_functions": decoded,
            "first_block": data["first_seen"],
            "last_block": data["last_seen"],
        })
    
    return sorted(results, key=lambda x: -x["total_calls"])

def detect_defi_pattern(contract_data):
    """Detect common DeFi patterns from function selectors"""
    patterns = []
    
    selectors = set()
    for func in contract_data.get("top_functions", []):
        selectors.add(func["selector"])
    
    # DEX patterns
    dex_sigs = {
        "0x38ed1739": "swapExactTokensForTokens",
        "0x7ff36ab5": "swapExactETHForTokens",
        "0x18cbafe5": "swapExactTokensForETH",
        "0x8803dbee": "swapTokensForExactTokens",
        "0x022c0d9f": "swap(uint256,uint256,address,bytes)",
        "0x128acb08": "swap(address,bool,int256,uint160,bytes)",
        "0x5c11d795": "swapExactTokensForTokensSupportingFeeOnTransferTokens",
        "0xfb3bdb41": "swapETHForExactTokens",
    }
    
    # Lending patterns
    lending_sigs = {
        "0xa0712d68": "mint(uint256)",
        "0xdb006a75": "redeem(uint256)",
        "0x2b3f4": "borrow(uint256)",
        "0x5cffe9de": "safeExecute(bytes)",
        "0x6e553f65": "deposit(uint256,address)",
        "0x69328dec": "withdraw(uint256,address)",
        "0x2e1a7d4d": "withdraw(uint256)",
        "0xd0e30db0": "deposit()",
    }
    
    # Bridge patterns
    bridge_sigs = {
        "0x2ef6f1ab": "mint((address,address,address,uint256,uint256))",
        "0xc6c3bbe6": "mint(address,address,uint256)",
        "0xabd31150": "supplyToBacking(uint256,uint256)",
        "0xcd2e9866": "totalBridgedOut()",
        "0x8b9e4f93": "bridgeTokens(address,uint256,uint32)",
        "0x3a44a237": "completeBridge(address,address,uint256)",
    }
    
    # Staking patterns
    staking_sigs = {
        "0xa694fc3a": "stake(uint256)",
        "0x2e17de78": "unstake(uint256)",
        "0x3d18b912": "getReward()",
        "0xc8e20db2": "withdraw(uint256)",
        "0x2b4eb875": "claimRewards()",
        "0x441a3e70": "withdraw(uint256)",
    }
    
    # Token patterns
    token_sigs = {
        "0xa9059cbb": "transfer(address,uint256)",
        "0x23b872dd": "transferFrom(address,address,uint256)",
        "0x095ea7b3": "approve(address,uint256)",
        "0xdd62ed3e": "allowance(address,address)",
        "0x70a08231": "balanceOf(address)",
        "0x18160ddd": "totalSupply()",
    }
    
    # Check matches
    for sel in selectors:
        if sel in dex_sigs:
            patterns.append(f"DEX: {dex_sigs[sel]}")
        if sel in lending_sigs:
            patterns.append(f"LENDING: {lending_sigs[sel]}")
        if sel in bridge_sigs:
            patterns.append(f"BRIDGE: {bridge_sigs[sel]}")
        if sel in staking_sigs:
            patterns.append(f"STAKING: {staking_sigs[sel]}")
        if sel in token_sigs:
            patterns.append(f"TOKEN: {token_sigs[sel]}")
    
    return list(set(patterns))

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Scan testnet blocks for active contracts")
    parser.add_argument("-b", "--blocks", type=int, default=10, help="Number of blocks to scan")
    parser.add_argument("-m", "--min-calls", type=int, default=2, help="Minimum calls to include")
    parser.add_argument("-s", "--start", type=int, help="Start block (default: latest)")
    parser.add_argument("-o", "--output", help="Output JSON file")
    parser.add_argument("--no-filter", action="store_true", help="Don't filter by contract code")
    args = parser.parse_args()
    
    # Get latest block
    latest = cast_cmd(["block-number"])
    if not latest:
        print("Failed to get latest block")
        sys.exit(1)
    
    latest = int(latest)
    start = args.start or latest
    
    print(f"Chain: {CHAIN}")
    print(f"RPC: {RPC}")
    print(f"Latest block: {latest}")
    print(f"Scanning from: {start}")
    print()
    
    # Scan
    contracts = scan_blocks(start, args.blocks)
    print(f"\nFound {len(contracts)} unique contracts with calls")
    
    # Filter
    filtered = filter_contracts(contracts, args.min_calls, not args.no_filter)
    print(f"After filtering: {len(filtered)} contracts")
    
    # Detect patterns
    for contract in filtered:
        contract["patterns"] = detect_defi_pattern(contract)
    
    # Output
    output = {
        "chain": CHAIN,
        "rpc": RPC,
        "blocks_scanned": args.blocks,
        "start_block": start,
        "end_block": start - args.blocks + 1,
        "timestamp": datetime.now().isoformat(),
        "contracts": filtered,
    }
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(output, f, indent=2)
        print(f"\nSaved to {args.output}")
    else:
        print("\n" + "=" * 60)
        print("TOP ACTIVE CONTRACTS")
        print("=" * 60)
        
        for i, c in enumerate(filtered[:20], 1):
            print(f"\n{i}. {c['address']}")
            print(f"   Calls: {c['total_calls']} | Callers: {c['unique_callers']}")
            print(f"   Value: {c['value_total_eth']:.4f} ETH")
            if c["patterns"]:
                print(f"   Patterns: {', '.join(c['patterns'])}")
            print(f"   Top functions:")
            for func in c["top_functions"][:3]:
                print(f"     {func['selector']} → {func['name']} ({func['count']}x)")

if __name__ == "__main__":
    main()
