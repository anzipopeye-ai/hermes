#!/usr/bin/env python3
"""
Interface — Unified CLI for Contract Interaction Toolkit
========================================================
One command to rule them all.

Usage:
    python interface.py read --rpc <RPC> --addr <ADDR> --var <VAR>
    python interface.py encode --sig "transfer(address,uint256)" --args "0x1234,100"
    python interface.py check --abi <ABI_FILE>
    python interface.py simulate --rpc <RPC> --addr <ADDR> --call "owner()"
    python interface.py scan --abi <ABI_FILE> --rpc <RPC> --addr <ADDR>
"""

import argparse
import subprocess
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def run_script(script_name: str, args: list):
    """Run a sub-script with arguments."""
    script_path = os.path.join(SCRIPT_DIR, script_name)
    cmd = [sys.executable, script_path] + args
    result = subprocess.run(cmd)
    sys.exit(result.returncode)


def cmd_read(args):
    """Read contract state."""
    script_args = ["--rpc", args.rpc, "--addr", args.addr]
    if args.var:
        script_args.extend(["--var", args.var])
    if args.key:
        script_args.extend(["--key", args.key])
    if args.slot is not None:
        script_args.extend(["--slot", str(args.slot)])
    if args.all:
        script_args.append("--all")
    if args.json:
        script_args.append("--json")
    run_script("state_reader.py", script_args)


def cmd_encode(args):
    """Encode calldata."""
    script_args = []
    if args.sig:
        script_args.extend(["--sig", args.sig])
    if args.args:
        script_args.extend(["--args", args.args])
    if args.abi:
        script_args.extend(["--abi", args.abi])
    if args.func:
        script_args.extend(["--func", args.func])
    if args.json:
        script_args.append("--json")
    run_script("calldata_encoder.py", script_args)


def cmd_check(args):
    """Check permissions."""
    script_args = ["--abi", args.abi]
    if args.contract:
        script_args.extend(["--contract", args.contract])
    if args.rpc:
        script_args.extend(["--rpc", args.rpc])
    if args.verbose:
        script_args.append("--verbose")
    if args.json:
        script_args.append("--json")
    run_script("permission_checker.py", script_args)


def cmd_simulate(args):
    """Simulate call."""
    script_args = ["--rpc", args.rpc, "--addr", args.addr]
    if args.call:
        script_args.extend(["--call", args.call])
    if args.args:
        script_args.extend(["--args", args.args])
    if args.sender:
        script_args.extend(["--from", args.sender])
    if args.value:
        script_args.extend(["--value", args.value])
    if args.estimate:
        script_args.append("--estimate")
    if args.json:
        script_args.append("--json")
    run_script("call_simulator.py", script_args)


def cmd_scan(args):
    """Full security scan: permissions + state + simulation."""
    print("\n" + "="*60)
    print("FULL SECURITY SCAN")
    print("="*60)
    
    # Step 1: Permission analysis
    print("\n[1/3] Analyzing permissions...")
    check_args = ["--abi", args.abi]
    if args.contract:
        check_args.extend(["--contract", args.contract])
    if args.rpc:
        check_args.extend(["--rpc", args.rpc])
    subprocess.run([sys.executable, os.path.join(SCRIPT_DIR, "permission_checker.py")] + check_args)
    
    # Step 2: Read state
    if args.rpc and args.addr:
        print("\n[2/3] Reading contract state...")
        read_args = ["--rpc", args.rpc, "--addr", args.addr, "--all"]
        subprocess.run([sys.executable, os.path.join(SCRIPT_DIR, "state_reader.py")] + read_args)
    else:
        print("\n[2/3] Skipping state read (no RPC/addr provided)")
    
    # Step 3: Summary
    print("\n[3/3] Scan complete!")
    print("\nNext steps:")
    print("  - Review CRITICAL/HIGH functions for access control")
    print("  - Check state variables for manipulation points")
    print("  - Use 'simulate' to test exploit paths")
    print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description="Contract Interaction Toolkit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Read contract state
  %(prog)s read --rpc http://localhost:8545 --addr 0x1234... --var owner

  # Encode calldata
  %(prog)s encode --sig "transfer(address,uint256)" --args "0xdead,1000"

  # Check permissions
  %(prog)s check --abi contract.json

  # Simulate call
  %(prog)s simulate --rpc http://localhost:8545 --addr 0x1234... --call "owner()"

  # Full scan
  %(prog)s scan --abi contract.json --rpc http://localhost:8545 --addr 0x1234...
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Read command
    read_parser = subparsers.add_parser("read", help="Read contract state")
    read_parser.add_argument("--rpc", required=True, help="RPC URL")
    read_parser.add_argument("--addr", required=True, help="Contract address")
    read_parser.add_argument("--var", help="Variable name")
    read_parser.add_argument("--key", help="Mapping key")
    read_parser.add_argument("--slot", type=int, help="Storage slot")
    read_parser.add_argument("--all", action="store_true", help="Read all common vars")
    read_parser.add_argument("--json", action="store_true")
    read_parser.set_defaults(func=cmd_read)
    
    # Encode command
    encode_parser = subparsers.add_parser("encode", help="Encode calldata")
    encode_parser.add_argument("--sig", help="Function signature")
    encode_parser.add_argument("--args", help="Arguments")
    encode_parser.add_argument("--abi", help="ABI file")
    encode_parser.add_argument("--func", help="Function name")
    encode_parser.add_argument("--json", action="store_true")
    encode_parser.set_defaults(func=cmd_encode)
    
    # Check command
    check_parser = subparsers.add_parser("check", help="Check permissions")
    check_parser.add_argument("--abi", required=True, help="ABI file")
    check_parser.add_argument("--contract", help="Contract address")
    check_parser.add_argument("--rpc", help="RPC URL")
    check_parser.add_argument("--verbose", "-v", action="store_true")
    check_parser.add_argument("--json", action="store_true")
    check_parser.set_defaults(func=cmd_check)
    
    # Simulate command
    sim_parser = subparsers.add_parser("simulate", help="Simulate call")
    sim_parser.add_argument("--rpc", required=True, help="RPC URL")
    sim_parser.add_argument("--addr", required=True, help="Contract address")
    sim_parser.add_argument("--call", help="Function signature")
    sim_parser.add_argument("--args", help="Arguments")
    sim_parser.add_argument("--sender", help="Sender address")
    sim_parser.add_argument("--value", help="ETH value")
    sim_parser.add_argument("--estimate", action="store_true", help="Gas estimate only")
    sim_parser.add_argument("--json", action="store_true")
    sim_parser.set_defaults(func=cmd_simulate)
    
    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Full security scan")
    scan_parser.add_argument("--abi", required=True, help="ABI file")
    scan_parser.add_argument("--rpc", help="RPC URL")
    scan_parser.add_argument("--addr", help="Contract address")
    scan_parser.set_defaults(func=cmd_scan)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    args.func(args)


if __name__ == "__main__":
    main()
