#!/usr/bin/env python3
"""
Call Simulator
==============
Simulate contract calls without executing transactions.
Useful for testing exploit paths before writing PoC.

Usage:
    python call_simulator.py --rpc <RPC_URL> --addr <CONTRACT> --call <FUNCTION_SIG> --args <ARGS> --from <SENDER>
    python call_simulator.py --rpc <RPC_URL> --addr <CONTRACT> --call <FUNCTION_SIG> --args <ARGS> --value <ETH>

Examples:
    # Simulate a view call
    python call_simulator.py --rpc http://localhost:8545 --addr 0x1234... --call "owner()" --from 0xabcd...

    # Simulate a state-changing call (dry run)
    python call_simulator.py --rpc http://localhost:8545 --addr 0x1234... --call "transfer(address,uint256)" --args "0xdead,1000" --from 0xabcd...

    # Simulate with ETH value
    python call_simulator.py --rpc http://localhost:8545 --addr 0x1234... --call "deposit()" --value 1.0 --from 0xabcd...
"""

import argparse
import json
import subprocess
import sys
from typing import Any, Optional


def simulate_call(
    rpc_url: str,
    contract: str,
    function_sig: str,
    args: str = "",
    sender: str = "",
    value: str = "0"
) -> dict:
    """
    Simulate a contract call using cast call (view/pure) 
    or cast estimate-gas + cast run (state-changing).
    """
    result = {
        "contract": contract,
        "function": function_sig,
        "args": args,
        "sender": sender,
        "value": value,
        "success": False,
        "result": None,
        "error": None,
        "gas_estimate": None,
    }
    
    try:
        # Build cast command
        cmd = ["cast", "call", contract, function_sig]
        if args:
            # Parse args — cast expects each arg as separate item
            for arg in args.split(","):
                cmd.append(arg.strip())
        
        cmd.extend(["--rpc-url", rpc_url])
        
        if sender:
            cmd.extend(["--from", sender])
        
        if value and value != "0":
            cmd.extend(["--value", value])
        
        # Execute simulation
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if proc.returncode == 0:
            result["success"] = True
            result["result"] = proc.stdout.strip()
        else:
            result["error"] = proc.stderr.strip()
            # Try to extract revert reason
            if "revert" in proc.stderr.lower():
                result["revert_reason"] = extract_revert_reason(proc.stderr)
    
    except subprocess.TimeoutExpired:
        result["error"] = "Simulation timed out (30s)"
    except Exception as e:
        result["error"] = str(e)
    
    return result


def estimate_gas(
    rpc_url: str,
    contract: str,
    function_sig: str,
    args: str = "",
    sender: str = "",
    value: str = "0"
) -> dict:
    """Estimate gas for a transaction."""
    result = {
        "contract": contract,
        "function": function_sig,
        "gas_estimate": None,
        "success": False,
        "error": None,
    }
    
    try:
        cmd = ["cast", "estimate", contract, function_sig]
        if args:
            for arg in args.split(","):
                cmd.append(arg.strip())
        
        cmd.extend(["--rpc-url", rpc_url])
        
        if sender:
            cmd.extend(["--from", sender])
        
        if value and value != "0":
            cmd.extend(["--value", value])
        
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if proc.returncode == 0:
            result["success"] = True
            result["gas_estimate"] = int(proc.stdout.strip())
        else:
            result["error"] = proc.stderr.strip()
    
    except Exception as e:
        result["error"] = str(e)
    
    return result


def extract_revert_reason(error_msg: str) -> str:
    """Extract revert reason from error message."""
    # Common patterns in cast output
    import re
    
    # Pattern: "revert: ReasonString"
    match = re.search(r'revert[:\s]+(.+?)(?:\n|$)', error_msg, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Pattern: "Error(0x...)"
    match = re.search(r'Error\(0x([0-9a-fA-F]+)\)', error_msg)
    if match:
        return f"Custom error: 0x{match.group(1)}"
    
    return "Unknown revert reason"


def batch_simulate(rpc_url: str, contract: str, calls: list) -> list:
    """Simulate multiple calls in batch."""
    results = []
    for call in calls:
        result = simulate_call(
            rpc_url,
            contract,
            call["function"],
            call.get("args", ""),
            call.get("sender", ""),
            call.get("value", "0")
        )
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description="Call Simulator")
    parser.add_argument("--rpc", required=True, help="RPC URL")
    parser.add_argument("--addr", required=True, help="Contract address")
    parser.add_argument("--call", help="Function signature to simulate")
    parser.add_argument("--args", help="Comma-separated arguments")
    parser.add_argument("--from", dest="sender", help="Sender address (msg.sender)")
    parser.add_argument("--value", default="0", help="ETH value to send")
    parser.add_argument("--estimate", action="store_true", help="Estimate gas only")
    parser.add_argument("--batch", help="JSON file with batch calls")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    args = parser.parse_args()
    
    try:
        if args.batch:
            with open(args.batch, 'r') as f:
                calls = json.load(f)
            results = batch_simulate(args.rpc, args.addr, calls)
            output = results
        elif args.estimate:
            output = estimate_gas(
                args.rpc, args.addr, args.call,
                args.args or "", args.sender or "", args.value
            )
        elif args.call:
            output = simulate_call(
                args.rpc, args.addr, args.call,
                args.args or "", args.sender or "", args.value
            )
        else:
            parser.print_help()
            sys.exit(1)
        
        if args.json:
            print(json.dumps(output, indent=2))
        else:
            if isinstance(output, list):
                for i, res in enumerate(output):
                    status = "✓" if res["success"] else "✗"
                    print(f"[{status}] Call {i+1}: {res['function']}")
                    if res["success"]:
                        print(f"  Result: {res['result']}")
                    else:
                        print(f"  Error: {res['error']}")
            else:
                status = "✓" if output["success"] else "✗"
                print(f"[{status}] {output['function']}")
                if output["success"]:
                    print(f"  Result: {output['result']}")
                else:
                    print(f"  Error: {output['error']}")
    
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
