#!/usr/bin/env python3
"""
Contract State Reader
=====================
Read any contract state variable via RPC.
Works with any EVM chain — just provide RPC URL + contract address.

Usage:
    python state_reader.py --rpc <RPC_URL> --addr <CONTRACT> --var <VARIABLE>
    python state_reader.py --rpc <RPC_URL> --addr <CONTRACT> --var <MAPPING> --key <KEY>
    python state_reader.py --rpc <RPC_URL> --addr <CONTRACT> --all

Examples:
    # Read simple state variable
    python state_reader.py --rpc http://localhost:8545 --addr 0x1234... --var owner

    # Read mapping
    python state_reader.py --rpc http://localhost:8545 --addr 0x1234... --var balanceOf --key 0xabcd...

    # Read all public variables
    python state_reader.py --rpc http://localhost:8545 --addr 0x1234... --all
"""

import argparse
import json
import subprocess
import sys
from typing import Any, Optional


def cast_call(rpc_url: str, contract: str, function_sig: str, calldata: str = "") -> str:
    """Execute cast call and return result."""
    cmd = ["cast", "call", contract, function_sig]
    if calldata:
        cmd.append("--rpc-url")
        cmd.append(rpc_url)
        cmd.append(calldata)
    else:
        cmd.extend(["--rpc-url", rpc_url])
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise Exception(f"cast call failed: {result.stderr.strip()}")
    return result.stdout.strip()


def read_state_variable(rpc_url: str, contract: str, variable: str) -> Any:
    """Read a simple state variable."""
    try:
        result = cast_call(rpc_url, contract, f"{variable}()")
        return {"variable": variable, "value": result, "raw": result}
    except Exception as e:
        return {"variable": variable, "error": str(e)}


def read_mapping(rpc_url: str, contract: str, mapping: str, key: str) -> Any:
    """Read a mapping value."""
    try:
        # Compute storage slot: keccak256(abi.encode(key, slot_of_mapping))
        # This is simplified — in practice you'd compute the actual slot
        result = cast_call(rpc_url, contract, f"{mapping}(address)", key)
        return {"mapping": mapping, "key": key, "value": result, "raw": result}
    except Exception as e:
        return {"mapping": mapping, "key": key, "error": str(e)}


def read_all_public_vars(rpc_url: str, contract: str) -> list:
    """Read common public variables (ERC20-like)."""
    common_vars = [
        ("name", "string"),
        ("symbol", "string"),
        ("decimals", "uint8"),
        ("totalSupply", "uint256"),
        ("owner", "address"),
    ]
    
    results = []
    for var_name, var_type in common_vars:
        try:
            result = cast_call(rpc_url, contract, f"{var_name}()")
            results.append({
                "name": var_name,
                "type": var_type,
                "value": result,
                "status": "ok"
            })
        except Exception as e:
            results.append({
                "name": var_name,
                "type": var_type,
                "error": str(e),
                "status": "failed"
            })
    
    return results


def read_storage_slot(rpc_url: str, contract: str, slot: int) -> str:
    """Read raw storage slot."""
    hex_slot = hex(slot)
    result = subprocess.run(
        ["cast", "storage", contract, hex_slot, "--rpc-url", rpc_url],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        raise Exception(f"cast storage failed: {result.stderr.strip()}")
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description="Contract State Reader")
    parser.add_argument("--rpc", required=True, help="RPC URL (e.g., http://localhost:8545)")
    parser.add_argument("--addr", required=True, help="Contract address")
    parser.add_argument("--var", help="Variable name to read")
    parser.add_argument("--key", help="Key for mapping lookup")
    parser.add_argument("--slot", type=int, help="Raw storage slot to read")
    parser.add_argument("--all", action="store_true", help="Read all common public variables")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    args = parser.parse_args()
    
    try:
        if args.slot is not None:
            result = read_storage_slot(args.rpc, args.addr, args.slot)
            output = {"slot": args.slot, "value": result}
        elif args.var and args.key:
            output = read_mapping(args.rpc, args.addr, args.var, args.key)
        elif args.var:
            output = read_state_variable(args.rpc, args.addr, args.var)
        elif args.all:
            output = read_all_public_vars(args.rpc, args.addr)
        else:
            parser.print_help()
            sys.exit(1)
        
        if args.json:
            print(json.dumps(output, indent=2))
        else:
            if isinstance(output, list):
                for item in output:
                    if item.get("status") == "ok":
                        print(f"{item['name']} ({item['type']}): {item['value']}")
                    else:
                        print(f"{item['name']} ({item['type']}): FAILED - {item.get('error', 'unknown')}")
            elif "error" in output:
                print(f"ERROR: {output['error']}")
            else:
                print(f"{output.get('variable', output.get('mapping', 'slot'))}: {output['value']}")
    
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
