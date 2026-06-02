#!/usr/bin/env python3
"""
Contract Analyzer
Deep analysis of smart contracts:
- Bytecode analysis
- Storage layout detection
- Function signature extraction
- Proxy detection
- DeFi pattern classification
"""

import json
import subprocess
import sys
import os
import re

RPC = os.environ.get("SEPOLIA_RPC", "https://ethereum-sepolia-rpc.publicnode.com")

def cast_cmd(args, rpc=None):
    cmd = ["cast"] + args + ["--rpc-url", rpc or RPC]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.stdout.strip()
    except:
        return None

def get_bytecode(address):
    return cast_cmd(["code", address])

def get_bytecode_size(address):
    code = get_bytecode(address)
    if not code or code == "0x":
        return 0
    return (len(code) - 2) // 2

def extract_selectors(bytecode):
    """Extract function selectors from bytecode"""
    if not bytecode or bytecode == "0x":
        return []
    
    # Find PUSH4 opcodes followed by 4-byte selectors
    selectors = set()
    i = 2  # Skip "0x"
    while i < len(bytecode) - 10:
        # Look for 63 (PUSH4) opcode
        if bytecode[i:i+2] == "63":
            selector = "0x" + bytecode[i+2:i+10]
            if re.match(r'^0x[0-9a-f]{8}$', selector):
                selectors.add(selector)
            i += 10
        else:
            i += 2
    
    return sorted(list(selectors))

def decode_selector(selector):
    result = cast_cmd(["4byte", selector])
    if result and result.strip():
        # Take first line, strip whitespace
        first_line = result.strip().split("\n")[0].strip()
        if first_line and not first_line.startswith("Error"):
            return first_line
    return "unknown"

def detect_proxy(bytecode):
    """Detect if contract is a proxy"""
    if not bytecode:
        return None
    
    proxy_indicators = {
        "363d3d373d3d3d363d73": "Minimal Proxy (EIP-1167)",
        "3d602d80600a3d3981f3": "EIP-1167 Proxy",
        "6080604052": "Standard Contract",
    }
    
    for pattern, name in proxy_indicators.items():
        if pattern in bytecode:
            return name
    
    # Check for delegatecall pattern
    if "f4" in bytecode:  # DELEGATECALL opcode
        return "Possible Proxy (has DELEGATECALL)"
    
    return None

def detect_storage_patterns(address):
    """Read common storage slots to detect DeFi state"""
    patterns = {}
    
    # Slot 0: Often owner/admin
    slot0 = cast_cmd(["storage", address, "0"])
    if slot0 and slot0 != "0x0000000000000000000000000000000000000000000000000000000000000000":
        patterns["slot_0"] = slot0
    
    # Slot 1: Often implementation (proxy)
    slot1 = cast_cmd(["storage", address, "1"])
    if slot1 and slot1 != "0x0000000000000000000000000000000000000000000000000000000000000000":
        patterns["slot_1"] = slot1
    
    # EIP-1967 implementation slot
    impl_slot = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
    impl = cast_cmd(["storage", address, impl_slot])
    if impl and impl != "0x0000000000000000000000000000000000000000000000000000000000000000":
        patterns["eip1967_impl"] = impl
    
    # EIP-1967 admin slot
    admin_slot = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
    admin = cast_cmd(["storage", address, admin_slot])
    if admin and admin != "0x0000000000000000000000000000000000000000000000000000000000000000":
        patterns["eip1967_admin"] = admin
    
    return patterns

def get_eth_balance(address):
    balance = cast_cmd(["balance", address])
    if balance:
        try:
            return int(balance) / 1e18
        except:
            return 0
    return 0

def get_tx_count(address):
    nonce = cast_cmd(["nonce", address])
    if nonce:
        try:
            return int(nonce)
        except:
            return 0
    return 0

def analyze_contract(address, chain="sepolia", rpc=None):
    """Full contract analysis"""
    global RPC
    if rpc:
        RPC = rpc
    
    print(f"\n{'='*60}")
    print(f"CONTRACT ANALYSIS: {address}")
    print(f"Chain: {chain}")
    print(f"{'='*60}")
    
    result = {
        "address": address,
        "chain": chain,
        "bytecode_size": 0,
        "is_contract": False,
        "proxy": None,
        "selectors": [],
        "decoded_functions": [],
        "storage": {},
        "balance_eth": 0,
        "tx_count": 0,
    }
    
    # Basic info
    code = get_bytecode(address)
    if not code or code == "0x":
        print("❌ Not a contract (EOA)")
        result["balance_eth"] = get_eth_balance(address)
        result["tx_count"] = get_tx_count(address)
        print(f"   Balance: {result['balance_eth']:.4f} ETH")
        print(f"   Tx count: {result['tx_count']}")
        return result
    
    result["is_contract"] = True
    result["bytecode_size"] = (len(code) - 2) // 2
    print(f"✅ Contract ({result['bytecode_size']} bytes)")
    
    # Proxy detection
    proxy = detect_proxy(code)
    result["proxy"] = proxy
    if proxy:
        print(f"🔄 Proxy: {proxy}")
    
    # Extract selectors
    selectors = extract_selectors(code)
    result["selectors"] = selectors
    print(f"\n📋 Function Selectors ({len(selectors)}):")
    
    for sel in selectors[:20]:
        name = decode_selector(sel)
        result["decoded_functions"].append({"selector": sel, "name": name})
        print(f"   {sel} → {name}")
    
    if len(selectors) > 20:
        print(f"   ... and {len(selectors) - 20} more")
    
    # Storage analysis
    storage = detect_storage_patterns(address)
    result["storage"] = storage
    if storage:
        print(f"\n💾 Storage Slots:")
        for slot, value in storage.items():
            print(f"   {slot}: {value[:20]}...")
    
    # Balance
    balance = get_eth_balance(address)
    result["balance_eth"] = balance
    print(f"\n💰 Balance: {balance:.4f} ETH")
    
    return result

def classify_contract(analysis):
    """Classify contract type based on analysis"""
    patterns = set()
    
    selectors = {f["name"] for f in analysis.get("decoded_functions", [])}
    
    # Token patterns
    if "transfer(address,uint256)" in selectors and "balanceOf(address)" in selectors:
        patterns.add("ERC20_TOKEN")
    
    if "transferFrom(address,address,uint256)" in selectors:
        patterns.add("ERC20_TOKEN")
    
    if "approve(address,uint256)" in selectors:
        patterns.add("ERC20_TOKEN")
    
    # DEX patterns
    if any("swap" in s.lower() for s in selectors):
        patterns.add("DEX")
    
    if any("addLiquidity" in s for s in selectors):
        patterns.add("DEX")
    
    # Lending patterns
    if any("borrow" in s.lower() for s in selectors):
        patterns.add("LENDING")
    
    if any("repay" in s.lower() for s in selectors):
        patterns.add("LENDING")
    
    if any("liquidat" in s.lower() for s in selectors):
        patterns.add("LENDING")
    
    # Staking patterns
    if any("stake" in s.lower() for s in selectors):
        patterns.add("STAKING")
    
    if any("unstake" in s.lower() for s in selectors):
        patterns.add("STAKING")
    
    if any("claim" in s.lower() for s in selectors):
        patterns.add("STAKING")
    
    # Bridge patterns
    if any("bridge" in s.lower() for s in selectors):
        patterns.add("BRIDGE")
    
    if "supplyToBacking" in selectors:
        patterns.add("BRIDGE")
    
    # Proxy
    if analysis.get("proxy"):
        patterns.add("PROXY")
    
    return list(patterns)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Analyze a smart contract")
    parser.add_argument("address", help="Contract address")
    parser.add_argument("-c", "--chain", default="sepolia", help="Chain name")
    parser.add_argument("-r", "--rpc", help="RPC URL override")
    parser.add_argument("-o", "--output", help="Output JSON file")
    args = parser.parse_args()
    
    analysis = analyze_contract(args.address, args.chain, args.rpc)
    
    # Classify
    classification = classify_contract(analysis)
    analysis["classification"] = classification
    
    if classification:
        print(f"\n🏷️  Classification: {', '.join(classification)}")
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(analysis, f, indent=2)
        print(f"\nSaved to {args.output}")

if __name__ == "__main__":
    main()
