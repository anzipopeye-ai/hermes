# RPC Endpoints Configuration
# Copy to .env or source before running tools

# ============================================================
# BSC (Binance Smart Chain)
# ============================================================

# Primary (public, rate-limited)
export BSC_RPC_PRIMARY="https://bsc-dataseed.binance.org"

# Secondary (public, different provider)
export BSC_RPC_SECONDARY="https://bsc-dataseed1.binance.org"
export BSC_RPC_TERTIARY="https://bsc-dataseed2.binance.org"

# Private (Infura - dari memory user)
export BSC_RPC_INFURA="https://bsc-mainnet.infura.io/v3/2eb30dbe58454e4580c31e094cb60626"

# Archive node (untuk historical state - important for replay)
# Options: QuickNode, Alchemy, Chainstack
# export BSC_RPC_ARCHIVE="https://bsc-mainnet.g.alchemy.com/v2/YOUR_KEY"

# Default RPC (fallback chain)
export BSC_RPC="${BSC_RPC_PRIMARY}"

# ============================================================
# BSCScan API
# ============================================================
export BSCSCAN_API_KEY="9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
export BSCSCAN_API="https://api.etherscan.io/v2/api?chainid=56&apikey=${BSCSCAN_API_KEY}"

# ============================================================
# Helper: Test all RPCs
# ============================================================
test_rpcs() {
    echo "=== Testing RPC Endpoints ==="
    for name in PRIMARY SECONDARY TERTIARY INFURA; do
        var="BSC_RPC_${name}"
        url="${!var}"
        if [ -z "$url" ]; then continue; fi
        result=$(cast block-number --rpc-url "$url" 2>/dev/null)
        if [ $? -eq 0 ]; then
            echo "  $name: OK (block $result)"
        else
            echo "  $name: FAIL"
        fi
    done
}

# ============================================================
# Helper: Smart RPC with fallback
# ============================================================
bsc_rpc() {
    # Try each RPC in order, return first that works
    for url in "$BSC_RPC_PRIMARY" "$BSC_RPC_SECONDARY" "$BSC_RPC_INFURA"; do
        if cast block-number --rpc-url "$url" >/dev/null 2>&1; then
            echo "$url"
            return 0
        fi
    done
    echo "ERROR: All RPCs failed" >&2
    return 1
}
