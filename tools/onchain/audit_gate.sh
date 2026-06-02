#!/bin/bash
# ============================================================
# AUDIT GATE - HAKIM AKHIR
# ============================================================
# Semua finding HARUS lewat gate ini sebelum di-claim.
# Model tidak boleh claim "ini bug" tanpa bukti dari tools.
#
# Flow:
#   1. forge build → compile
#   2. forge test → unit tests + PoC
#   3. slither → static analysis
#   4. semgrep → pattern matching
#   5. proxy_check → upgradeability checks
#   6. confidence_score → auto-score setiap finding
#   7. VERDICT → claimable atau tidak
#
# Usage:
#   ./audit_gate.sh <target_dir> [rpc_url] [proxy_addr]
#
# Exit codes:
#   0 = findings verified, bisa di-claim
#   1 = critical failure, jangan claim apa-apa
#   2 = ada finding tapi confidence rendah
# ============================================================

set -e

TARGET_DIR="${1:-.}"
RPC_URL="${2:-https://bsc-dataseed.binance.org}"
PROXY_ADDR="${3:-}"
BSCSCAN_KEY="9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
export PATH="$HOME/.foundry/bin:$HOME/.local/bin:$PATH"

GATE_DIR="$TARGET_DIR/audit_gate_results"
mkdir -p "$GATE_DIR"
REPORT="$GATE_DIR/gate_$(date +%Y%m%d_%H%M%S).txt"
FINDINGS_JSON="$GATE_DIR/findings.json"

# Initialize findings array
echo '{"findings":[],"gate_status":"PENDING"}' > "$FINDINGS_JSON"

pass() { echo "  [PASS] $1" | tee -a "$REPORT"; }
fail() { echo "  [FAIL] $1" | tee -a "$REPORT"; }
warn() { echo "  [WARN] $1" | tee -a "$REPORT"; }
info() { echo "  [INFO] $1" | tee -a "$REPORT"; }

EXIT_CODE=0
TOTAL_FINDINGS=0
VERIFIED_FINDINGS=0

echo "============================================" | tee -a "$REPORT"
echo "  AUDIT GATE - HAKIM AKHIR" | tee -a "$REPORT"
echo "  Target: $TARGET_DIR" | tee -a "$REPORT"
echo "  Time: $(date)" | tee -a "$REPORT"
echo "============================================" | tee -a "$REPORT"
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 1: COMPILATION
# ============================================================
echo "=== STEP 1: COMPILATION ===" | tee -a "$REPORT"
COMPILE_OK=false
if [ -f "$TARGET_DIR/foundry.toml" ] || [ -f "$TARGET_DIR/remappings.txt" ]; then
    cd "$TARGET_DIR"
    if forge build 2>&1 | tail -5 | tee -a "$REPORT"; then
        pass "Compilation successful"
        COMPILE_OK=true
    else
        fail "Compilation failed - STOPPING GATE"
        echo '{"findings":[],"gate_status":"COMPILE_FAILED"}' > "$FINDINGS_JSON"
        exit 1
    fi
else
    # Try to compile .sol files directly
    for sol in "$TARGET_DIR"/*.sol; do
        if [ -f "$sol" ]; then
            if forge build --contracts "$sol" 2>/dev/null; then
                COMPILE_OK=true
                break
            fi
        fi
    done
    if [ "$COMPILE_OK" = false ]; then
        warn "No foundry.toml - manual compilation needed"
    fi
fi
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 2: UNIT TESTS & PoC VERIFICATION
# ============================================================
echo "=== STEP 2: UNIT TESTS & PoC ===" | tee -a "$REPORT"
POC_PASS=false
POC_OUTPUT=""

if [ -d "$TARGET_DIR/test" ] || [ -d "$TARGET_DIR/tests" ]; then
    cd "$TARGET_DIR"
    POC_OUTPUT=$(forge test -vv 2>&1)
    POC_EXIT=$?
    echo "$POC_OUTPUT" | tail -10 | tee -a "$REPORT"

    if [ $POC_EXIT -eq 0 ]; then
        pass "All tests passed"
        POC_PASS=true
        # Count passed tests
        PASSED=$(echo "$POC_OUTPUT" | grep -c "PASS" || echo 0)
        info "Tests passed: $PASSED"
    else
        fail "Some tests failed"
        FAILED=$(echo "$POC_OUTPUT" | grep -c "FAIL" || echo 0)
        info "Tests failed: $FAILED"
    fi
else
    warn "No test directory - PoC not verified"
fi
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 3: STATIC ANALYSIS (Slither)
# ============================================================
echo "=== STEP 3: SLITHER ===" | tee -a "$REPORT"
SLITHER_PASS=false
SLITHER_OUTPUT=""
SLITHER_JSON="$GATE_DIR/slither_$(date +%Y%m%d_%H%M%S).json"

if command -v slither &> /dev/null && [ "$COMPILE_OK" = true ]; then
    cd "$TARGET_DIR"
    SLITHER_OUTPUT=$(slither . --json "$SLITHER_JSON" 2>&1)
    SLITHER_EXIT=$?

    if [ -f "$SLITHER_JSON" ]; then
        HIGH=$(python3 -c "
import json
try:
    d=json.load(open('$SLITHER_JSON'))
    print(len([r for r in d.get('results',{}).get('detectors',[]) if r.get('impact')=='High']))
except: print(0)
" 2>/dev/null)
        MED=$(python3 -c "
import json
try:
    d=json.load(open('$SLITHER_JSON'))
    print(len([r for r in d.get('results',{}).get('detectors',[]) if r.get('impact')=='Medium']))
except: print(0)
" 2>/dev/null)
        LOW=$(python3 -c "
import json
try:
    d=json.load(open('$SLITHER_JSON'))
    print(len([r for r in d.get('results',{}).get('detectors',[]) if r.get('impact')=='Low']))
except: print(0)
" 2>/dev/null)

        TOTAL=$((HIGH + MED + LOW))
        info "Slither findings: High=$HIGH, Medium=$MED, Low=$LOW"

        if [ "$HIGH" -gt 0 ]; then
            warn "High severity findings detected"
            SLITHER_PASS=true
        elif [ "$MED" -gt 0 ]; then
            info "Medium severity findings"
            SLITHER_PASS=true
        else
            pass "No high/medium findings"
        fi
    fi
else
    warn "Slither not available or compilation failed"
fi
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 4: PATTERN MATCHING (Semgrep)
# ============================================================
echo "=== STEP 4: SEMGREP ===" | tee -a "$REPORT"
SEMGREP_PASS=false
SEMGREP_JSON="$GATE_DIR/semgrep_$(date +%Y%m%d_%H%M%S).json"

if command -v semgrep &> /dev/null; then
    cd "$TARGET_DIR"
    if semgrep --config "p/solidity" --json -o "$SEMGREP_JSON" . 2>/dev/null; then
        FINDINGS=$(python3 -c "
import json
try:
    d=json.load(open('$SEMGREP_JSON'))
    print(len(d.get('results',[])))
except: print(0)
" 2>/dev/null)
        info "Semgrep pattern matches: $FINDINGS"
        if [ "$FINDINGS" -gt 0 ]; then
            SEMGREP_PASS=true
        fi
    fi
else
    warn "Semgrep not available"
fi
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 5: PROXY CHECKS
# ============================================================
echo "=== STEP 5: PROXY CHECKS ===" | tee -a "$REPORT"
PROXY_SCRIPT="$(dirname "$0")/proxy_checker.py"

if [ -n "$PROXY_ADDR" ] && [ -f "$PROXY_SCRIPT" ]; then
    PROXY_OUTPUT=$(python3 "$PROXY_SCRIPT" "$PROXY_ADDR" "$RPC_URL" 2>&1)
    echo "$PROXY_OUTPUT" | head -20 | tee -a "$REPORT"

    # Check for critical issues
    if echo "$PROXY_OUTPUT" | grep -q "NOT INITIALIZED"; then
        warn "Proxy not initialized - CRITICAL"
    fi
    if echo "$PROXY_OUTPUT" | grep -q "IMPLEMENTATION IS ZERO"; then
        warn "Implementation is zero - CRITICAL"
    fi
else
    info "No proxy address provided or script missing"
fi
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 6: CONFIDENCE SCORING
# ============================================================
echo "=== STEP 6: CONFIDENCE SCORING ===" | tee -a "$REPORT"
CONFIDENCE_SCRIPT="$(dirname "$0")/confidence_scorer.py"

if [ -f "$CONFIDENCE_SCRIPT" ]; then
    # Score based on what tools found
    echo "Scoring findings..." | tee -a "$REPORT"
    echo "" | tee -a "$REPORT"

    # Example: if PoC passed and slither found something
    if [ "$POC_PASS" = true ]; then
        SCORE_OUTPUT=$(python3 "$CONFIDENCE_SCRIPT" --quick true "$SLITHER_PASS" "$SEMGREP_PASS" 2>&1)
        echo "$SCORE_OUTPUT" | tee -a "$REPORT"
    elif [ "$SLITHER_PASS" = true ]; then
        SCORE_OUTPUT=$(python3 "$CONFIDENCE_SCRIPT" --quick false true "$SEMGREP_PASS" 2>&1)
        echo "$SCORE_OUTPUT" | tee -a "$REPORT"
    elif [ "$SEMGREP_PASS" = true ]; then
        SCORE_OUTPUT=$(python3 "$CONFIDENCE_SCRIPT" --quick false false true 2>&1)
        echo "$SCORE_OUTPUT" | tee -a "$REPORT"
    else
        echo "  No findings to score" | tee -a "$REPORT"
    fi
else
    warn "confidence_scorer.py not found"
fi
echo "" | tee -a "$REPORT"

# ============================================================
# STEP 7: FINAL VERDICT
# ============================================================
echo "============================================" | tee -a "$REPORT"
echo "  FINAL VERDICT" | tee -a "$REPORT"
echo "============================================" | tee -a "$REPORT"
echo "" | tee -a "$REPORT"

VERDICT="NONE"
REASON=""

if [ "$COMPILE_OK" = false ]; then
    VERDICT="BLOCKED"
    REASON="Compilation failed"
elif [ "$POC_PASS" = true ] && [ "$SLITHER_PASS" = true ]; then
    VERDICT="HIGH"
    REASON="PoC passed + Slither detected issues"
    EXIT_CODE=0
elif [ "$POC_PASS" = true ]; then
    VERDICT="HIGH"
    REASON="PoC passed (manual verification)"
    EXIT_CODE=0
elif [ "$SLITHER_PASS" = true ] || [ "$SEMGREP_PASS" = true ]; then
    VERDICT="MEDIUM"
    REASON="Static analysis detected issues (no PoC)"
    EXIT_CODE=2
else
    VERDICT="LOW"
    REASON="No tool verification - manual review only"
    EXIT_CODE=2
fi

echo "  Verdict: $VERDICT" | tee -a "$REPORT"
echo "  Reason: $REASON" | tee -a "$REPORT"
echo "" | tee -a "$REPORT"

# Rules reminder
echo "  CLAIMING RULES:" | tee -a "$REPORT"
echo "  ┌─────────────┬────────────────────────────────────┐" | tee -a "$REPORT"
echo "  │ Confidence  │ Requirement                        │" | tee -a "$REPORT"
echo "  ├─────────────┼────────────────────────────────────┤" | tee -a "$REPORT"
echo "  │ HIGH        │ PoC test pass (forge test)         │" | tee -a "$REPORT"
echo "  │ MEDIUM      │ Slither/Semgrep detect             │" | tee -a "$REPORT"
echo "  │ LOW         │ Manual review only                 │" | tee -a "$REPORT"
echo "  │ NONE        │ Tidak bisa di-claim                │" | tee -a "$REPORT"
echo "  └─────────────┴────────────────────────────────────┘" | tee -a "$REPORT"
echo "" | tee -a "$REPORT"

if [ "$VERDICT" = "HIGH" ]; then
    echo "  ✅ Finding bisa di-claim dengan confidence HIGH" | tee -a "$REPORT"
elif [ "$VERDICT" = "MEDIUM" ]; then
    echo "  ⚠️  Finding bisa di-claim dengan confidence MEDIUM" | tee -a "$REPORT"
    echo "  Perlu PoC untuk upgrade ke HIGH" | tee -a "$REPORT"
elif [ "$VERDICT" = "LOW" ]; then
    echo "  ⚠️  Finding cuma bisa di-claim dengan confidence LOW" | tee -a "$REPORT"
    echo "  Perlu Slither/Semgrep/PoC untuk upgrade" | tee -a "$REPORT"
else
    echo "  ❌ Tidak ada finding yang bisa di-claim" | tee -a "$REPORT"
fi

echo "" | tee -a "$REPORT"
echo "  Gate report: $REPORT" | tee -a "$REPORT"
echo "  Slither JSON: $SLITHER_JSON" | tee -a "$REPORT"
echo "============================================" | tee -a "$REPORT"

# Update findings JSON
python3 -c "
import json
data = {
    'findings': [],
    'gate_status': '$VERDICT',
    'gate_reason': '$REASON',
    'poc_pass': $POC_PASS,
    'slither_pass': $SLITHER_PASS,
    'semgrep_pass': $SEMGREP_PASS,
    'report': '$REPORT'
}
with open('$FINDINGS_JSON', 'w') as f:
    json.dump(data, f, indent=2)
" 2>/dev/null

exit $EXIT_CODE
