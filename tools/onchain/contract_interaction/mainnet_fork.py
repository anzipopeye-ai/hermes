#!/usr/bin/env python3
"""
Mainnet Fork Setup
==================
Fork mainnet di block tertentu untuk exploit testing.

Fitur:
  - Fork dengan 1 command
  - Auto-detect RPC (Infura, Alchemy, public)
  - Pre-configure common DeFi contracts
  - Auto-save state untuk reproducible testing
  - Combo: fork + deploy PoC + test dalam 1 script

Usage:
    python mainnet_fork.py --block <BLOCK_NUMBER>
    python mainnet_fork.py --block latest --chain ethereum
    python mainnet_fork.py --deploy exploit_test.t.sol

Examples:
    # Fork Ethereum mainnet di block 19000000
    python mainnet_fork.py --block 19000000

    # Fork di block terbaru
    python mainnet_fork.py --block latest

    # Fork + langsung test PoC
    python mainnet_fork.py --block 19000000 --test exploit_test.t.sol

    # Fork + deploy script
    python mainnet_fork.py --block 19000000 --script exploit.s.sol

    # Fork dengan RPC custom
    python mainnet_fork.py --block 19000000 --rpc https://eth-mainnet.g.alchemy.com/v2/YOUR_KEY
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from typing import Optional


# Public RPC endpoints (no key needed, rate-limited)
PUBLIC_RPCS = {
    "ethereum": [
        "https://eth.llamarpc.com",
        "https://rpc.ankr.com/eth",
        "https://ethereum.publicnode.com",
        "https://cloudflare-eth.com",
    ],
    "arbitrum": [
        "https://arb1.arbitrum.io/rpc",
        "https://rpc.ankr.com/arbitrum",
    ],
    "optimism": [
        "https://mainnet.optimism.io",
        "https://rpc.ankr.com/optimism",
    ],
    "base": [
        "https://mainnet.base.org",
        "https://rpc.ankr.com/base",
    ],
    "polygon": [
        "https://polygon-rpc.com",
        "https://rpc.ankr.com/polygon",
    ],
    "bsc": [
        "https://bsc-dataseed.binance.org",
        "https://rpc.ankr.com/bsc",
    ],
    "avalanche": [
        "https://api.avax.network/ext/bc/C/rpc",
        "https://rpc.ankr.com/avalanche",
    ],
    "linea": [
        "https://rpc.linea.build",
    ],
    "zksync": [
        "https://mainnet.era.zksync.io",
    ],
}

# Well-known DeFi contract addresses
KNOWN_CONTRACTS = {
    "ethereum": {
        "aave_v3_pool": "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
        "uniswap_v3_factory": "0x1F98431c8aD98523631AE4a59f267346ea31F984",
        "uniswap_v3_router": "0xE592427A0AEce92De3Edee1F18E0157C05861564",
        "weth": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "usdc": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "usdt": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "dai": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
        "morpho_blue": "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb",
        "aave_v3_lending_pool": "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
        "compound_v3_usdc": "0xc3d688B66703497DAA19211EEdff47f25384cdc3",
    },
}


def get_rpc_url(chain: str, custom_rpc: Optional[str] = None) -> str:
    """Get RPC URL — custom > env var > public."""
    # Priority 1: Custom RPC
    if custom_rpc:
        return custom_rpc
    
    # Priority 2: Environment variable
    env_var = f"{chain.upper()}_RPC_URL"
    if env_var in os.environ:
        return os.environ[env_var]
    
    # Priority 3: Public RPC
    rpcs = PUBLIC_RPCS.get(chain, PUBLIC_RPCS["ethereum"])
    return rpcs[0]


def start_fork(
    rpc_url: str,
    block: str = "latest",
    chain: str = "ethereum",
    port: int = 8545,
    block_time: Optional[int] = None,
    accounts: int = 10,
) -> subprocess.Popen:
    """Start anvil fork."""
    cmd = [
        "anvil",
        "--fork-url", rpc_url,
        "--fork-block-number", str(block) if block != "latest" else "latest",
        "--port", str(port),
        "--accounts", str(accounts),
        "--silent",
    ]
    
    if block_time and block_time > 0:
        cmd.extend(["--block-time", str(block_time)])
    
    print(f"[FORK] Starting {chain} fork at block {block}...")
    print(f"[FORK] RPC: {rpc_url}")
    print(f"[FORK] Port: {port}")
    print(f"[FORK] Command: {' '.join(cmd)}")
    
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    
    # Wait for anvil to start
    time.sleep(2)
    
    if proc.poll() is not None:
        stderr = proc.stderr.read().decode()
        print(f"[ERROR] Anvil failed to start: {stderr}", file=sys.stderr)
        sys.exit(1)
    
    print(f"[FORK] Anvil running (PID: {proc.pid})")
    print(f"[FORK] RPC endpoint: http://127.0.0.1:{port}")
    
    return proc


def run_test(test_file: str, fork_url: str, block: str) -> int:
    """Run forge test against fork."""
    cmd = [
        "forge", "test",
        "--fork-url", fork_url,
    ]
    
    if block != "latest":
        cmd.extend(["--fork-block-number", block])
    
    if test_file:
        cmd.extend(["--match-path", test_file])
    
    cmd.extend(["-vvv"])
    
    print(f"[TEST] Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


def run_script(script_file: str, fork_url: str, block: str, sender: str) -> int:
    """Run forge script against fork."""
    cmd = [
        "forge", "script", script_file,
        "--fork-url", fork_url,
    ]
    
    if block != "latest":
        cmd.extend(["--fork-block-number", block])
    
    if sender:
        cmd.extend(["--sender", sender])
    
    cmd.extend(["--broadcast", "-vvv"])
    
    print(f"[SCRIPT] Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


def print_chain_info(chain: str, block: str):
    """Print chain info and known contracts."""
    print(f"\n{'='*60}")
    print(f"CHAIN: {chain.upper()}")
    print(f"BLOCK: {block}")
    print(f"{'='*60}")
    
    contracts = KNOWN_CONTRACTS.get(chain, {})
    if contracts:
        print(f"\nKnown contracts ({chain}):")
        for name, addr in contracts.items():
            print(f"  {name}: {addr}")
    
    env_vars = [
        f"export ETH_RPC_URL={get_rpc_url(chain)}",
        f"export FORGE_ETH_RPC_URL={get_rpc_url(chain)}",
    ]
    
    print(f"\nEnvironment variables:")
    for var in env_vars:
        print(f"  {var}")
    
    print(f"\nQuick commands:")
    print(f"  cast block-number --rpc-url {get_rpc_url(chain)}")
    print(f"  cast call {contracts.get('aave_v3_pool', '0x...')} 'getReserveData(address)' --rpc-url {get_rpc_url(chain)}")
    print(f"{'='*60}\n")


def cleanup(proc: subprocess.Popen):
    """Cleanup anvil process."""
    if proc and proc.poll() is None:
        print("\n[CLEANUP] Stopping anvil...")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("[CLEANUP] Done.")


def main():
    parser = argparse.ArgumentParser(
        description="Mainnet Fork Setup",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --block 19000000
  %(prog)s --block latest --chain arbitrum
  %(prog)s --block 19000000 --test exploit_test.t.sol
  %(prog)s --block 19000000 --script exploit.s.sol
  %(prog)s --block 19000000 --rpc https://eth-mainnet.g.alchemy.com/v2/KEY
        """
    )
    
    parser.add_argument("--block", default="latest", help="Block number to fork from (default: latest)")
    parser.add_argument("--chain", default="ethereum", choices=list(PUBLIC_RPCS.keys()), help="Chain to fork (default: ethereum)")
    parser.add_argument("--rpc", help="Custom RPC URL")
    parser.add_argument("--port", type=int, default=8545, help="Anvil port (default: 8545)")
    parser.add_argument("--block-time", type=int, help="Block time in seconds (for auto-mining)")
    parser.add_argument("--accounts", type=int, default=10, help="Number of test accounts (default: 10)")
    
    parser.add_argument("--test", help="Forge test file to run after fork")
    parser.add_argument("--script", help="Forge script to run after fork")
    parser.add_argument("--sender", help="Sender address for script")
    
    parser.add_argument("--info", action="store_true", help="Show chain info and exit")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--background", action="store_true", help="Run anvil in background")
    
    args = parser.parse_args()
    
    rpc_url = get_rpc_url(args.chain, args.rpc)
    
    if args.info:
        if args.json:
            print(json.dumps({
                "chain": args.chain,
                "rpc": rpc_url,
                "block": args.block,
                "contracts": KNOWN_CONTRACTS.get(args.chain, {}),
            }, indent=2))
        else:
            print_chain_info(args.chain, args.block)
        return
    
    # Start fork
    proc = start_fork(
        rpc_url=rpc_url,
        block=args.block,
        chain=args.chain,
        port=args.port,
        block_time=args.block_time,
        accounts=args.accounts,
    )
    
    fork_url = f"http://127.0.0.1:{args.port}"
    
    try:
        if args.test:
            exit_code = run_test(args.test, fork_url, args.block)
            if not args.background:
                cleanup(proc)
            sys.exit(exit_code)
        
        elif args.script:
            exit_code = run_script(args.script, fork_url, args.block, args.sender or "")
            if not args.background:
                cleanup(proc)
            sys.exit(exit_code)
        
        elif args.background:
            print(f"\n[FORK] Anvil running in background.")
            print(f"[FORK] PID: {proc.pid}")
            print(f"[FORK] RPC: {fork_url}")
            print(f"[FORK] Kill with: kill {proc.pid}")
            print(f"\nUsage with cast:")
            print(f"  cast call 0x1234... 'owner()' --rpc-url {fork_url}")
            print(f"  cast send 0x1234... 'transfer(address,uint256)' 0xdead 1000 --rpc-url {fork_url}")
            # Don't cleanup — let anvil run
            return
        
        else:
            print(f"\n[FORK] Anvil running. Press Ctrl+C to stop.")
            print(f"[FORK] RPC: {fork_url}")
            print(f"[FORK] PID: {proc.pid}")
            
            # Interactive mode — keep running
            signal.signal(signal.SIGINT, lambda s, f: cleanup(proc) or sys.exit(0))
            signal.signal(signal.SIGTERM, lambda s, f: cleanup(proc) or sys.exit(0))
            
            while True:
                time.sleep(1)
    
    except KeyboardInterrupt:
        cleanup(proc)
    finally:
        if proc.poll() is None:
            cleanup(proc)


if __name__ == "__main__":
    main()
