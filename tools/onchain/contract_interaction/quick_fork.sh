#!/bin/bash
#
# Quick Fork — 1 command fork mainnet
#
# Usage:
#   ./quick_fork.sh                    # Fork Ethereum latest
#   ./quick_fork.sh 19000000           # Fork at specific block
#   ./quick_fork.sh latest arbitrum    # Fork Arbitrum latest
#   ./quick_fork.sh 19000000 ethereum  # Fork Ethereum at block
#
# Requirements:
#   - anvil (foundry) installed
#   - curl (for RPC check)
#

set -e

BLOCK="${1:-}"
CHAIN="${2:-ethereum}"

# RPC URLs — priority: env var > public
case "$CHAIN" in
    ethereum|eth)
        CHAIN="ethereum"
        RPC="${ETH_RPC_URL:-${ETHEREUM_RPC_URL:-https://eth.llamarpc.com}}"
        ;;
    arbitrum|arb)
        CHAIN="arbitrum"
        RPC="${ARBITRUM_RPC_URL:-https://arb1.arbitrum.io/rpc}"
        ;;
    optimism|op)
        CHAIN="optimism"
        RPC="${OPTIMISM_RPC_URL:-https://mainnet.optimism.io}"
        ;;
    base)
        RPC="${BASE_RPC_URL:-https://mainnet.base.org}"
        ;;
    polygon|matic)
        CHAIN="polygon"
        RPC="${POLYGON_RPC_URL:-https://polygon-rpc.com}"
        ;;
    bsc|bnb)
        CHAIN="bsc"
        RPC="${BSC_RPC_URL:-https://bsc-dataseed.binance.org}"
        ;;
    *)
        echo "Unknown chain: $CHAIN"
        echo "Available: ethereum, arbitrum, optimism, base, polygon, bsc"
        exit 1
        ;;
esac

# Auto-detect block if not provided or "latest"
if [ -z "$BLOCK" ] || [ "$BLOCK" = "latest" ]; then
    echo "Fetching latest block number..."
    BLOCK=$(curl -s --max-time 10 -X POST "$RPC" \
        -H "Content-Type: application/json" \
        -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
        | python3 -c "import sys,json; print(int(json.load(sys.stdin)['result'],16))" 2>/dev/null)
    
    if [ -z "$BLOCK" ]; then
        echo "WARNING: Could not fetch block number, using 1 block behind latest"
        BLOCK="latest"
    else
        echo "Latest block: $BLOCK"
    fi
fi

echo "=== Quick Fork ==="
echo "Chain:  $CHAIN"
echo "Block:  $BLOCK"
echo "RPC:    $RPC"
echo ""

# Check if anvil is available
if ! command -v anvil &> /dev/null; then
    echo "ERROR: anvil not found. Install foundry:"
    echo "  curl -L https://foundry.paradigm.xyz | bash"
    echo "  foundryup"
    exit 1
fi

# Check RPC
echo "Checking RPC..."
if ! curl -s --max-time 5 -X POST "$RPC" \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' | grep -q "result"; then
    echo "WARNING: RPC might not be accessible. Trying anyway..."
fi

echo ""
echo "Starting fork..."
echo ""

# Run anvil
export ETH_RPC_URL="$RPC"
export FORGE_ETH_RPC_URL="$RPC"

exec anvil \
    --fork-url "$RPC" \
    --fork-block-number "$BLOCK" \
    --port 8545 \
    --accounts 10 \
    --block-time 12
