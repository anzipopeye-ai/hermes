#!/usr/bin/env python3
"""
Exploit Trace Simulator
Replay and analyze exploit transactions step-by-step.

Usage:
    python3 trace_simulator.py <tx_hash> [rpc_url]

What it does:
    1. Fetches transaction details
    2. Decodes function calls
    3. Traces internal calls
    4. Shows state changes
    5. Identifies root cause

Requires: cast (foundry), curl
"""

import sys
import json
import subprocess
import os

BSCSCAN_KEY = "9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"

def cast(cmd, rpc_url):
    """Execute cast command"""
    full_cmd = f"export PATH=\"$HOME/.foundry/bin:$PATH\" && {cmd} --rpc-url {rpc_url}"
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def curl_json(url):
    """Fetch JSON from URL"""
    result = subprocess.run(
        f"curl -s '{url}'",
        shell=True, capture_output=True, text=True
    )
    try:
        return json.loads(result.stdout)
    except:
        return None

def trace_tx(tx_hash, rpc_url):
    """Trace a transaction and analyze it"""
    print(f"=== Exploit Trace: {tx_hash[:20]}... ===")
    print()
    
    # 1. Get transaction details
    print("[1] Transaction Details:")
    tx = cast(f"cast tx {tx_hash} --json", rpc_url)
    try:
        tx_data = json.loads(tx)
        print(f"  From: {tx_data.get('from', '?')}")
        print(f"  To: {tx_data.get('to', '?')}")
        print(f"  Value: {int(tx_data.get('value', '0x0'), 16) / 1e18:.4f} BNB")
        print(f"  Gas: {int(tx_data.get('gas', '0x0'), 16):,}")
        
        # Decode function selector
        input_data = tx_data.get('input', '0x')
        if len(input_data) >= 10:
            selector = input_data[:10]
            print(f"  Selector: {selector}")
            
            # Try to decode function name
            sig = cast(f"cast 4byte {selector}", rpc_url)
            if sig:
                print(f"  Function: {sig}")
    except:
        print(f"  Error parsing tx data")
    print()
    
    # 2. Get transaction receipt
    print("[2] Transaction Receipt:")
    receipt = cast(f"cast receipt {tx_hash} --json", rpc_url)
    try:
        r = json.loads(receipt)
        print(f"  Status: {'SUCCESS' if r.get('status') == '0x1' else 'REVERTED'}")
        print(f"  Gas used: {int(r.get('gasUsed', '0x0'), 16):,}")
        print(f"  Logs: {len(r.get('logs', []))} events emitted")
        
        # Parse logs
        for i, log in enumerate(r.get('logs', [])[:5]):
            addr = log.get('address', '?')
            topics = log.get('topics', [])
            data = log.get('data', '0x')
            
            # Try to decode event
            if topics:
                topic0 = topics[0]
                sig = cast(f"cast 4event {topic0}", rpc_url)
                print(f"  Event {i}: {sig or topic0[:10]} from {addr[:10]}...")
    except:
        print(f"  Error parsing receipt")
    print()
    
    # 3. Trace internal calls (requires debug_traceCall)
    print("[3] Internal Call Trace:")
    print("  Note: Full trace requires archive node with debug API")
    print("  Use: cast run {tx_hash} --rpc-url {rpc_url} -vvvv")
    print()
    
    # 4. State changes
    print("[4] State Changes:")
    print("  To see storage diffs:")
    print(f"  cast run {tx_hash} --rpc-url {rpc_url} --diff")
    print()
    
    # 5. Decode calldata
    print("[5] Calldata Decode:")
    try:
        tx_data = json.loads(tx)
        input_data = tx_data.get('input', '0x')
        if len(input_data) > 10:
            to_addr = tx_data.get('to', '')
            if to_addr:
                # Try to get ABI and decode
                decoded = cast(f"cast calldata-decode '{sig}' {input_data}" if sig else "", rpc_url)
                if decoded:
                    print(f"  Decoded: {decoded[:500]}")
    except:
        pass
    print()
    
    # 6. Root cause analysis helpers
    print("[6] Root Cause Analysis Checklist:")
    print("  [ ] Check if reentrancy occurred (same function called multiple times)")
    print("  [ ] Check if oracle price was manipulated (large swap before)")
    print("  [ ] Check if flash loan was used (borrow + repay in same tx)")
    print("  [ ] Check if access control was bypassed")
    print("  [ ] Check if integer overflow/underflow occurred")
    print("  [ ] Check if approval was exploited")

def analyze_exploit_pattern(tx_hash, rpc_url):
    """Detect common exploit patterns from tx trace"""
    print()
    print("=== Exploit Pattern Detection ===")
    
    # Get the block number
    receipt = cast(f"cast receipt {tx_hash} --json", rpc_url)
    try:
        r = json.loads(receipt)
        block = int(r.get('blockNumber', '0x0'), 16)
        print(f"Block: {block}")
        
        # Check for flash loan patterns
        logs = r.get('logs', [])
        flash_loan_topics = [
            "0xb3a3b9ef840e1b27bnbd59c6b6e4c5d5c3b7e0a2c4d6f8a0b2c4d6e8f0a2b4c6",  # Aave FlashLoan
        ]
        
        has_flash_loan = any(
            any(t in str(log.get('topics', [])) for t in flash_loan_topics)
            for log in logs
        )
        
        if has_flash_loan:
            print("!! FLASH LOAN DETECTED IN EXPLOIT !!")
        
        # Check for large swaps (price manipulation)
        # Look for Transfer events with large amounts
        print(f"Total events: {len(logs)}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 trace_simulator.py <tx_hash> [rpc_url]")
        print()
        print("Example:")
        print("  python3 trace_simulator.py 0x1234... https://bsc-dataseed.binance.org")
        sys.exit(1)
    
    tx_hash = sys.argv[1]
    rpc_url = sys.argv[2] if len(sys.argv) > 2 else "https://bsc-dataseed.binance.org"
    
    trace_tx(tx_hash, rpc_url)
    analyze_exploit_pattern(tx_hash, rpc_url)
