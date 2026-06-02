#!/usr/bin/env python3
"""
Permission Checker
==================
Automatically map access control for a contract.
Scans ABI for modifiers and role-based access patterns.

Usage:
    python permission_checker.py --abi <ABI_FILE> [--contract <ADDRESS> --rpc <RPC_URL>]

Examples:
    # Static analysis from ABI
    python permission_checker.py --abi contract.json

    # With on-chain verification
    python permission_checker.py --abi contract.json --contract 0x1234... --rpc http://localhost:8545
"""

import argparse
import json
import re
import subprocess
import sys
from typing import Any, Optional


# Common modifier patterns in Solidity
MODIFIER_PATTERNS = {
    "onlyOwner": ["owner", "admin", "governance", "dao"],
    "onlyAdmin": ["admin", "management", "operator"],
    "onlyRole": ["role", "hasRole", "ROLE_"],
    "requireAuth": ["auth", "authorized", "approved"],
    "timelock": ["timelock", "pending", "queued"],
    "multisig": ["multisig", "confirm", "execute"],
}

# Function categories by security sensitivity
SENSITIVITY_CATEGORIES = {
    "CRITICAL": [
        "upgrade", "migrate", "pause", "unpause",
        "setOwner", "transferOwnership", "renounceOwnership",
        "mint", "burn", "pause", "unpause",
        "emergency", "seize", "freeze", "unfreeze",
    ],
    "HIGH": [
        "setFee", "setRate", "setCap", "setLimit",
        "withdraw", "transfer", "approve",
        "setAdapter", "addAdapter", "removeAdapter",
        "setRecipient", "setOracle",
    ],
    "MEDIUM": [
        "deposit", "borrow", "repay", "liquidate",
        "supply", "redeem", "stake", "unstake",
        "claim", "harvest",
    ],
    "LOW": [
        "get", "view", "preview", "estimate",
        "balanceOf", "totalSupply",
    ],
}


def load_abi(abi_file: str) -> list:
    """Load ABI from file — handles both raw ABI array and Forge/Hardhat output format."""
    with open(abi_file, 'r') as f:
        data = json.load(f)
    
    # Handle Forge build output: {"abi": [...], "bytecode": "..."}
    if isinstance(data, dict) and 'abi' in data:
        return data['abi']
    
    # Handle Hardhat/Truffle artifacts: {"abi": [...], ...}
    if isinstance(data, dict) and 'abi' in data:
        return data['abi']
    
    # Handle raw ABI array: [...]
    if isinstance(data, list):
        return data
    
    raise ValueError(f"Cannot parse ABI from {abi_file} — expected list or dict with 'abi' key")


def analyze_abi(abi_file: str) -> dict:
    """Analyze ABI for access control patterns."""
    abi = load_abi(abi_file)
    
    analysis = {
        "total_functions": 0,
        "external_functions": [],
        "admin_functions": [],
        "critical_functions": [],
        "high_functions": [],
        "medium_functions": [],
        "low_functions": [],
        "possible_bypasses": [],
        "role_mapping": {},
    }
    
    for item in abi:
        if item.get('type') != 'function':
            continue
        
        analysis["total_functions"] += 1
        func_name = item['name']
        func_type = item.get('stateMutability', 'nonpayable')
        
        # Categorize by sensitivity
        category = "LOW"
        for cat, keywords in SENSITIVITY_CATEGORIES.items():
            if any(kw.lower() in func_name.lower() for kw in keywords):
                category = cat
                break
        
        func_info = {
            "name": func_name,
            "signature": build_signature(item),
            "mutability": func_type,
            "category": category,
            "inputs": item.get('inputs', []),
        }
        
        # Check for common access patterns
        if any(kw in func_name for kw in ["set", "add", "remove", "enable", "disable"]):
            analysis["admin_functions"].append(func_info)
        
        if any(kw in func_name for kw in ["upgrade", "migrate", "pause", "mint", "burn"]):
            analysis["critical_functions"].append(func_info)
        
        if category == "HIGH":
            analysis["high_functions"].append(func_info)
        elif category == "MEDIUM":
            analysis["medium_functions"].append(func_info)
        elif category == "LOW":
            analysis["low_functions"].append(func_info)
        
        # Check for potential access control bypasses
        if item.get('stateMutability') == 'payable':
            analysis["possible_bypasses"].append({
                "function": func_name,
                "reason": "Payable function - potential reentrancy or value manipulation"
            })
        
        if not item.get('inputs'):  # No input validation possible
            analysis["possible_bypasses"].append({
                "function": func_name,
                "reason": "No parameters - may lack input validation"
            })
    
    return analysis


def build_signature(func_abi: dict) -> str:
    """Build function signature from ABI entry."""
    inputs = func_abi.get('inputs', [])
    types = [inp.get('type', 'unknown') for inp in inputs]
    return f"{func_abi['name']}({','.join(types)})"


def check_on_chain(rpc_url: str, contract: str, analysis: dict) -> dict:
    """Verify access control on-chain."""
    # This would call the contract to check actual owner/admin
    # For now, return static analysis
    analysis["on_chain_verified"] = False
    analysis["note"] = "On-chain verification requires RPC connection"
    return analysis


def print_analysis(analysis: dict, verbose: bool = False):
    """Print formatted analysis."""
    print("\n" + "="*60)
    print("ACCESS CONTROL ANALYSIS")
    print("="*60)
    
    print(f"\nTotal functions: {analysis['total_functions']}")
    
    if analysis['critical_functions']:
        print(f"\n🔴 CRITICAL FUNCTIONS ({len(analysis['critical_functions'])}):")
        for func in analysis['critical_functions']:
            print(f"  - {func['signature']} [{func['mutability']}]")
            if verbose:
                for inp in func['inputs']:
                    print(f"    Input: {inp.get('name', '?')} ({inp.get('type', '?')})")
    
    if analysis['admin_functions']:
        print(f"\n🟡 ADMIN FUNCTIONS ({len(analysis['admin_functions'])}):")
        for func in analysis['admin_functions']:
            print(f"  - {func['signature']} [{func['mutability']}]")
    
    if analysis['high_functions']:
        print(f"\n🟠 HIGH SENSITIVITY ({len(analysis['high_functions'])}):")
        for func in analysis['high_functions']:
            print(f"  - {func['signature']} [{func['mutability']}]")
    
    if analysis['medium_functions']:
        print(f"\n🟢 MEDIUM SENSITIVITY ({len(analysis['medium_functions'])}):")
        for func in analysis['medium_functions']:
            print(f"  - {func['signature']} [{func['mutability']}]")
    
    if analysis['low_functions']:
        print(f"\n⚪ LOW SENSITIVITY ({len(analysis['low_functions'])}):")
        for func in analysis['low_functions']:
            print(f"  - {func['signature']} [{func['mutability']}]")
    
    if analysis['possible_bypasses']:
        print(f"\n⚠️  POSSIBLE ACCESS CONTROL ISSUES ({len(analysis['possible_bypasses'])}):")
        for issue in analysis['possible_bypasses']:
            print(f"  - {issue['function']}: {issue['reason']}")
    
    print("\n" + "="*60)


def main():
    parser = argparse.ArgumentParser(description="Permission Checker")
    parser.add_argument("--abi", required=True, help="ABI JSON file path")
    parser.add_argument("--contract", help="Contract address for on-chain verification")
    parser.add_argument("--rpc", help="RPC URL for on-chain verification")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    args = parser.parse_args()
    
    try:
        analysis = analyze_abi(args.abi)
        
        if args.contract and args.rpc:
            analysis = check_on_chain(args.rpc, args.contract, analysis)
        
        if args.json:
            print(json.dumps(analysis, indent=2))
        else:
            print_analysis(analysis, args.verbose)
    
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
