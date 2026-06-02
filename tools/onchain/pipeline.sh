#!/bin/bash
# ============================================================
# AUDIT PIPELINE - Full workflow setelah nemu target
# ============================================================
# Usage: ./pipeline.sh <target_name> <proxy_addr> [rpc_url]
#
# Flow:
#   1. fetch_source.py     → ambil source code dari BSCScan
#   2. bscscan_query.py    → query contract details
#   3. analyze_contracts.py → analisa struktur contract
#   4. proxy_checker.py    → cek proxy/upgradeability
#   5. exploit_patterns    → forge test exploit patterns
#   6. invariant_tests     → forge test invariant
#   7. trace_simulator     → trace analysis
#   8. audit_gate.sh       → HAKIM AKHIR (PASS/FAIL)
#
# Jika PASS → real fork test
# Jika FAIL → cari target lain
# ============================================================

set -e

TARGET_NAME="${1:?Usage: ./pipeline.sh <target_name> <proxy_addr> [rpc_url]}"
PROXY_ADDR="${2:-}"
RPC_URL="${3:-https://bsc-mainnet.infura.io/v3/2eb30dbe58454e4580c31e094cb60626}"
BSCSCAN_KEY="9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"

TOOLS_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGETS_DIR="$TOOLS_DIR/../targets"
TARGET_DIR="$TARGETS_DIR/$TARGET_NAME"

export PATH="$HOME/.foundry/bin:$HOME/.local/bin:$PATH"

echo "============================================"
echo "  AUDIT PIPELINE"
echo "  Target: $TARGET_NAME"
echo "  Proxy: ${PROXY_ADDR:-N/A}"
echo "  RPC: ${RPC_URL:0:40}..."
echo "============================================"
echo ""

mkdir -p "$TARGET_DIR"

# ============================================================
# STEP 1: FETCH SOURCE CODE
# ============================================================
echo "=== STEP 1: Fetch Source Code ==="
if [ -f "$TOOLS_DIR/fetch_source.py" ]; then
    python3 "$TOOLS_DIR/fetch_source.py" "$TARGET_NAME" "$BSCSCAN_KEY" "$TARGET_DIR"
else
    echo "  fetch_source.py not found - skipping"
fi
echo ""

# ============================================================
# STEP 2: BSCSCAN QUERY
# ============================================================
echo "=== STEP 2: BSCScan Query ==="
if [ -f "$TOOLS_DIR/bscscan_query.py" ]; then
    python3 "$TOOLS_DIR/bscscan_query.py" "$TARGET_NAME" "$BSCSCAN_KEY" > "$TARGET_DIR/bscscan_info.txt"
    cat "$TARGET_DIR/bscscan_info.txt" | head -20
else
    echo "  bscscan_query.py not found - skipping"
fi
echo ""

# ============================================================
# STEP 3: ANALYZE CONTRACTS
# ============================================================
echo "=== STEP 3: Analyze Contracts ==="
if [ -f "$TOOLS_DIR/analyze_contracts.py" ]; then
    python3 "$TOOLS_DIR/analyze_contracts.py" "$TARGET_DIR" > "$TARGET_DIR/analysis.txt"
    cat "$TARGET_DIR/analysis.txt" | head -30
else
    echo "  analyze_contracts.py not found - skipping"
fi
echo ""

# ============================================================
# STEP 4: PROXY CHECKS
# ============================================================
echo "=== STEP 4: Proxy Checks ==="
if [ -n "$PROXY_ADDR" ] && [ -f "$TOOLS_DIR/proxy_checker.py" ]; then
    python3 "$TOOLS_DIR/proxy_checker.py" "$PROXY_ADDR" "$RPC_URL" | tee "$TARGET_DIR/proxy_report.txt"
else
    echo "  No proxy address or script missing - skipping"
fi
echo ""

# ============================================================
# STEP 5: EXPLOIT PATTERN TESTS
# ============================================================
echo "=== STEP 5: Exploit Pattern Tests ==="
EXPLOIT_SUITE="$TOOLS_DIR/exploit_suite"
if [ -d "$EXPLOIT_SUITE" ]; then
    # Copy exploit suite to target for testing
    cp -r "$EXPLOIT_SUITE" "$TARGET_DIR/"
    cd "$TARGET_DIR"
    
    # Run exploit patterns
    forge test -vvv --match-path "exploit_suite/P_ExploitPatterns.t.sol" --fork-url "$RPC_URL" 2>&1 | tee "$TARGET_DIR/exploit_test.txt"
    EXPLOIT_EXIT=$?
    echo ""
    if [ $EXPLOIT_EXIT -eq 0 ]; then
        echo "  Exploit patterns: PASS"
    else
        echo "  Exploit patterns: FAIL (check exploit_test.txt)"
    fi
else
    echo "  exploit_suite not found - skipping"
fi
echo ""

# ============================================================
# STEP 6: INVARIANT TESTS
# ============================================================
echo "=== STEP 6: Invariant Tests ==="
if [ -d "$EXPLOIT_SUITE" ]; then
    cd "$TARGET_DIR"
    forge test -vvv --match-path "exploit_suite/P_InvariantTemplate.t.sol" --fork-url "$RPC_URL" 2>&1 | tee "$TARGET_DIR/invariant_test.txt"
    INVARIANT_EXIT=$?
    echo ""
    if [ $INVARIANT_EXIT -eq 0 ]; then
        echo "  Invariant tests: PASS"
    else
        echo "  Invariant tests: FAIL (check invariant_test.txt)"
    fi
else
    echo "  exploit_suite not found - skipping"
fi
echo ""

# ============================================================
# STEP 7: TRACE ANALYSIS
# ============================================================
echo "=== STEP 7: Trace Analysis ==="
if [ -f "$TOOLS_DIR/trace_simulator.py" ]; then
    echo "  Trace simulator ready for manual use"
    echo "  Usage: python3 $TOOLS_DIR/trace_simulator.py <tx_hash> $RPC_URL"
else
    echo "  trace_simulator.py not found - skipping"
fi
echo ""

# ============================================================
# STEP 8: AUDIT GATE (HAKIM AKHIR)
# ============================================================
echo "=== STEP 8: AUDIT GATE (HAKIM AKHIR) ==="
if [ -f "$TOOLS_DIR/audit_gate.sh" ]; then
    bash "$TOOLS_DIR/audit_gate.sh" "$TARGET_DIR" "$RPC_URL" "$PROXY_ADDR"
    GATE_EXIT=$?
else
    echo "  audit_gate.sh not found"
    GATE_EXIT=1
fi
echo ""

# ============================================================
# STEP 8b: FALSE NEGATIVE CHECK (jika FAIL)
# ============================================================
if [ $GATE_EXIT -ne 0 ]; then
    echo "=== STEP 8b: FALSE NEGATIVE CHECK ==="
    echo "  Gate FAIL - cek dulu sebelum buang target"
    echo ""
    
    FN_PASS=true
    
    # Check 1: Apakah compilation gagal karena dependency, bukan code issue?
    echo "  [1] Compilation check..."
    if [ -f "$TARGET_DIR/exploit_test.txt" ]; then
        if grep -q "No such file" "$TARGET_DIR/exploit_test.txt" 2>/dev/null || \
           grep -q "import" "$TARGET_DIR/exploit_test.txt" 2>/dev/null; then
            echo "      → FAIL karena dependency missing, bukan code issue"
            echo "      → Fix: tambahkan import/remappings, re-run pipeline"
            FN_PASS=false
        fi
    fi
    
    # Check 2: Apakah RPC timeout, bukan test gagal?
    echo "  [2] RPC timeout check..."
    if [ -f "$TARGET_DIR/exploit_test.txt" ]; then
        if grep -q "timeout" "$TARGET_DIR/exploit_test.txt" 2>/dev/null || \
           grep -q "connection" "$TARGET_DIR/exploit_test.txt" 2>/dev/null || \
           grep -q "rate limit" "$TARGET_DIR/exploit_test.txt" 2>/dev/null; then
            echo "      → FAIL karena RPC timeout/Rate limit"
            echo "      → Fix: ganti RPC endpoint, re-run pipeline"
            FN_PASS=false
        fi
    fi
    
    # Check 3: Apakah test setup salah, bukan vulnerability gak ada?
    echo "  [3] Test setup check..."
    if [ -f "$TARGET_DIR/exploit_test.txt" ]; then
        # Check if tests ran but no vulnerabilities found (vs tests didn't run)
        TESTS_RAN=$(grep -c "test_" "$TARGET_DIR/exploit_test.txt" 2>/dev/null || echo 0)
        if [ "$TESTS_RAN" -eq 0 ]; then
            echo "      → Tests tidak jalan - mungkin setup salah"
            echo "      → Fix: cek foundry.toml, re-run pipeline"
            FN_PASS=false
        fi
    fi
    
    # Check 4: Apakah slither gagal karena compiler version?
    echo "  [4] Slither compatibility check..."
    if [ -f "$TARGET_DIR/audit_gate_results/slither_"*.json ]; then
        SLITHER_JSON=$(ls -t "$TARGET_DIR/audit_gate_results/slither_"*.json 2>/dev/null | head -1)
        if [ -n "$SLITHER_JSON" ]; then
            if grep -q "Compilation" "$SLITHER_JSON" 2>/dev/null || \
               grep -q "solc" "$SLITHER_JSON" 2>/dev/null; then
                echo "      → Slither gagal karena solc version mismatch"
                echo "      → Fix: sesuaikan solc version, re-run pipeline"
                FN_PASS=false
            fi
        fi
    fi
    
    echo ""
    
    if [ "$FN_PASS" = true ]; then
        echo "  ✅ FALSE NEGATIVE CHECK: PASS"
        echo "  Tidak ada false negative terdeteksi"
        echo "  Target memang gak ada vuln → SKIP"
    else
        echo "  ⚠️  FALSE NEGATIVE DETECTED"
        echo "  Ada masalah di tooling, bukan di target"
        echo ""
        echo "  RECOMMENDATION:"
        echo "  1. Fix issue yang terdeteksi di atas"
        echo "  2. Re-run pipeline: ./tools/pipeline.sh $TARGET_NAME $PROXY_ADDR"
        echo "  3. Jika masih FAIL setelah fix → baru skip target"
        echo ""
        echo "  JANGAN LANGSUNG BUANG TARGET!"
    fi
fi
echo ""

# ============================================================
# FINAL VERDICT
# ============================================================
echo "============================================"
echo "  PIPELINE COMPLETE"
echo "============================================"
echo ""
if [ $GATE_EXIT -eq 0 ]; then
    echo "  ✅ VERDICT: PASS - Bisa lanjut real test"
    echo ""
    echo "  Next steps:"
    echo "  1. Forge fork test: forge test --fork-url $RPC_URL -vvvv"
    echo "  2. Build PoC exploit"
    echo "  3. Run audit_gate.sh lagi dengan PoC"
    echo "  4. Jika HIGH confidence → submit finding"
elif [ $GATE_EXIT -eq 2 ]; then
    echo "  ⚠️  VERDICT: MEDIUM - Perlu verifikasi lebih lanjut"
    echo ""
    echo "  Next steps:"
    echo "  1. Build PoC untuk upgrade ke HIGH"
    echo "  2. Jalankan slither --detect <specific_detector>"
    echo "  3. Re-run audit_gate.sh"
elif [ "$FN_PASS" = false ]; then
    echo "  ⚠️  VERDICT: FALSE NEGATIVE - Fix tooling dulu"
    echo ""
    echo "  Jangan buang target ini!"
    echo "  Fix issue di atas, re-run pipeline"
else
    echo "  ❌ VERDICT: FAIL - Target memang gak ada vuln"
    echo ""
    echo "  Sudah dicek false negative → clean"
    echo "  Boleh cari target lain"
fi

echo ""
echo "  Report: $TARGET_DIR/"
echo "============================================"
