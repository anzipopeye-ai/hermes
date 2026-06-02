#!/usr/bin/env python3
"""
Calldata Encoder
================
Encode function calldata for testing and exploit development.
Works with ABI files or manual signature input.

Usage:
    python calldata_encoder.py --abi <ABI_FILE> --func <FUNCTION_NAME> --args <ARGS>
    python calldata_encoder.py --sig "transfer(address,uint256)" --args "0x1234,1000"

Examples:
    # From ABI file
    python calldata_encoder.py --abi contract.json --func transfer --args "0xabcd1234,1000000000000000000"

    # Manual signature
    python calldata_encoder.py --sig "setFee(uint256)" --args "500"

    # Complex types (tuples, arrays)
    python calldata_encoder.py --sig "reallocate((address,uint256)[])" --args "[[0x1234,100]]"
"""

import argparse
import json
import subprocess
import sys
from typing import Any, Optional


def encode_with_signature(sig: str, args: str) -> str:
    """Encode calldata from function signature and args.
    
    Args can be comma-separated or space-separated.
    Example: "0xdead,1000" or "0xdead 1000"
    """
    # Split args on comma or space
    import re
    arg_list = re.split(r'[,\s]+', args.strip())
    arg_list = [a for a in arg_list if a]  # remove empty strings
    
    cmd = ["cast", "calldata", sig] + arg_list
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise Exception(f"cast calldata failed: {result.stderr.strip()}")
    return result.stdout.strip()


def load_abi(abi_file: str) -> list:
    """Load ABI from file — handles both raw ABI array and Forge/Hardhat output format."""
    with open(abi_file, 'r') as f:
        data = json.load(f)
    
    if isinstance(data, dict) and 'abi' in data:
        return data['abi']
    if isinstance(data, list):
        return data
    raise ValueError(f"Cannot parse ABI from {abi_file}")


def encode_from_abi(abi_file: str, func_name: str, args: list) -> str:
    """Encode calldata from ABI file."""
    abi = load_abi(abi_file)
    
    # Find function in ABI
    func_abi = None
    for item in abi:
        if item.get('type') == 'function' and item.get('name') == func_name:
            func_abi = item
            break
    
    if not func_abi:
        raise Exception(f"Function '{func_name}' not found in ABI")
    
    # Build signature
    input_types = [inp['type'] for inp in func_abi.get('inputs', [])]
    sig = f"{func_name}({','.join(input_types)})"
    
    # Encode with cast
    args_str = ','.join(str(a) for a in args)
    return encode_with_signature(sig, args_str)


def decode_calldata(abi_file: str, calldata: str) -> dict:
    """Decode calldata using ABI."""
    cmd = ["cast", "decode-abi", "--abi", abi_file, calldata]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise Exception(f"decode failed: {result.stderr.strip()}")
    return {"decoded": result.stdout.strip()}


def get_function_selectors(abi_file: str) -> dict:
    """Get all function selectors from ABI."""
    with open(abi_file, 'r') as f:
        abi = json.load(f)
    
    selectors = {}
    for item in abi:
        if item.get('type') == 'function':
            name = item['name']
            input_types = [inp['type'] for inp in item.get('inputs', [])]
            sig = f"{name}({','.join(input_types)})"
            
            # Compute selector (first 4 bytes of keccak256)
            import hashlib
            selector = '0x' + hashlib.sha3_256(sig.encode()).hexdigest()[:8]
            
            selectors[selector] = {
                "name": name,
                "signature": sig,
                "inputs": item.get('inputs', []),
                "outputs": item.get('outputs', [])
            }
    
    return selectors


def main():
    parser = argparse.ArgumentParser(description="Calldata Encoder")
    parser.add_argument("--abi", help="ABI JSON file path")
    parser.add_argument("--func", help="Function name to encode")
    parser.add_argument("--sig", help="Manual function signature (e.g., transfer(address,uint256))")
    parser.add_argument("--args", help="Comma-separated arguments")
    parser.add_argument("--decode", help="Decode calldata (provide hex calldata)")
    parser.add_argument("--selectors", action="store_true", help="List all function selectors from ABI")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    args = parser.parse_args()
    
    try:
        if args.selectors and args.abi:
            selectors = get_function_selectors(args.abi)
            if args.json:
                print(json.dumps(selectors, indent=2))
            else:
                for sel, info in selectors.items():
                    print(f"{sel}  {info['signature']}")
        
        elif args.decode and args.abi:
            result = decode_calldata(args.abi, args.decode)
            print(json.dumps(result, indent=2) if args.json else result['decoded'])
        
        elif args.sig and args.args:
            calldata = encode_with_signature(args.sig, args.args)
            output = {"signature": args.sig, "args": args.args, "calldata": calldata}
            print(json.dumps(output, indent=2) if args.json else calldata)
        
        elif args.abi and args.func and args.args:
            args_list = args.args.split(',')
            calldata = encode_from_abi(args.abi, args.func, args_list)
            output = {"function": args.func, "args": args_list, "calldata": calldata}
            print(json.dumps(output, indent=2) if args.json else calldata)
        
        else:
            parser.print_help()
            sys.exit(1)
    
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
