#!/usr/bin/env python3
"""
Proxy/Upgradeability Checker
Automated storage layout analysis for upgradeable contracts.

Usage:
    python3 proxy_checker.py <proxy_address> [rpc_url]

Checks:
    1. ERC1967 slots (implementation, admin, beacon)
    2. Initializable state
    3. Storage layout collision risk
    4. UUPS vs Transparent proxy detection
    5. Implementation contract initialization status
"""

import sys
import json
import subprocess
import os

# Known storage slots
ERC1967_IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
ERC1967_ADMIN_SLOT = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
ERC1967_BEACON_SLOT = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
INITIALIZABLE_STORAGE = "0xf0c57e16840df040f15088dc2f81fe391c3923bec73e23a9662efc9c229c6a00"

def cast_call(cmd, rpc_url):
    """Execute cast command and return result"""
    full_cmd = f"export PATH=\"$HOME/.foundry/bin:$PATH\" && {cmd} --rpc-url {rpc_url}"
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def hex_to_address(hex_val):
    """Convert hex storage value to address"""
    if not hex_val or hex_val == "0x" + "0" * 64:
        return None
    # Take last 40 chars (20 bytes)
    return "0x" + hex_val[-40:]

def check_proxy(proxy_addr, rpc_url):
    """Main proxy check function"""
    print(f"=== Proxy Analysis: {proxy_addr} ===")
    print()
    
    # 1. Read ERC1967 slots
    print("[1] ERC1967 Slots:")
    impl_slot = cast_call(f"cast storage {proxy_addr} {ERC1967_IMPL_SLOT}", rpc_url)
    admin_slot = cast_call(f"cast storage {proxy_addr} {ERC1967_ADMIN_SLOT}", rpc_url)
    beacon_slot = cast_call(f"cast storage {proxy_addr} {ERC1967_BEACON_SLOT}", rpc_url)
    
    impl_addr = hex_to_address(impl_slot)
    admin_addr = hex_to_address(admin_slot)
    beacon_addr = hex_to_address(beacon_slot)
    
    print(f"  Implementation: {impl_addr or 'NOT SET'}")
    print(f"  Admin:          {admin_addr or 'NOT SET'}")
    print(f"  Beacon:         {beacon_addr or 'NOT SET'}")
    print()
    
    # 2. Detect proxy type
    print("[2] Proxy Type:")
    if beacon_addr:
        print("  Type: Beacon Proxy")
    elif impl_addr and admin_addr:
        print("  Type: Transparent Proxy")
    elif impl_addr and not admin_addr:
        print("  Type: UUPS Proxy")
    else:
        print("  !! NOT A PROXY or NOT INITIALIZED !!")
    print()
    
    # 3. Check initialization
    print("[3] Initialization Status:")
    init_slot = cast_call(f"cast storage {proxy_addr} {INITIALIZABLE_STORAGE}", rpc_url)
    init_version = int(init_slot, 16) if init_slot else 0
    print(f"  Initializable version: {init_version}")
    if init_version == 0:
        print("  !! CONTRACT NOT INITIALIZED - VULNERABLE !!")
        print("  Attacker can call initialize() and take ownership")
    print()
    
    # 4. Check implementation initialization
    if impl_addr:
        print(f"[4] Implementation Contract ({impl_addr}):")
        impl_init = cast_call(f"cast storage {impl_addr} {INITIALIZABLE_STORAGE}", rpc_url)
        impl_version = int(impl_init, 16) if impl_init else 0
        print(f"  Initializable version: {impl_version}")
        if impl_version == 0:
            print("  !! IMPLEMENTATION NOT INITIALIZED !!")
            print("  Risk: attacker can initialize implementation, then selfdestruct")
        print()
        
        # 5. Check implementation code size
        print("[5] Implementation Code:")
        impl_code = cast_call(f"cast code {impl_addr}", rpc_url)
        code_size = len(impl_code) // 2 - 1  # hex to bytes
        print(f"  Code size: {code_size} bytes")
        if code_size == 0:
            print("  !! IMPLEMENTATION HAS NO CODE !!")
        print()
    
    # 6. Storage collision check
    print("[6] Storage Collision Risk:")
    # Check first 20 slots for potential collisions
    dangerous_slots = []
    for i in range(20):
        slot_val = cast_call(f"cast storage {proxy_addr} {i}", rpc_url)
        if slot_val and slot_val != "0x" + "0" * 64:
            dangerous_slots.append((i, slot_val))
    
    if dangerous_slots:
        print(f"  Non-zero slots in first 20: {len(dangerous_slots)}")
        for slot, val in dangerous_slots[:5]:
            addr = hex_to_address(val)
            if addr:
                print(f"    Slot {slot}: {addr} (address)")
            else:
                print(f"    Slot {slot}: {int(val, 16)} (uint)")
    else:
        print("  All first 20 slots are zero (clean)")
    print()
    
    # 7. Recommendations
    print("[7] Recommendations:")
    if not impl_addr:
        print("  - Contract may not be a proxy - check if it's a regular contract")
    elif init_version == 0:
        print("  - CRITICAL: Initialize the contract immediately")
    else:
        print("  - Verify storage layout matches between proxy and implementation")
        print("  - Check that new implementation doesn't add storage before existing ones")
        print("  - Use forge inspect <Contract> storage-layout for detailed analysis")
    
    return {
        "implementation": impl_addr,
        "admin": admin_addr,
        "beacon": beacon_addr,
        "init_version": init_version,
        "proxy_type": "beacon" if beacon_addr else ("transparent" if admin_addr else "uups")
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 proxy_checker.py <proxy_address> [rpc_url]")
        sys.exit(1)
    
    proxy = sys.argv[1]
    rpc = sys.argv[2] if len(sys.argv) > 2 else "https://bsc-dataseed.binance.org"
    
    result = check_proxy(proxy, rpc)
    print()
    print("Result:", json.dumps(result, indent=2))
