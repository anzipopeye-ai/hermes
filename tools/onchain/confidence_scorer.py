#!/usr/bin/env python3
"""
Confidence Scoring System for Audit Findings

Setiap finding HARUS punya confidence score sebelum di-claim.
Score ditentukan oleh BUKTI TOOLS, bukan opini model.

Confidence Levels:
    HIGH   = Bisa di-reproduce dengan PoC (forge test pass)
    MEDIUM = Bisa di-detect dengan static analysis (slither/semgrep)
    LOW    = Manual code review saja, gak ada tool verification

Rules:
    - Model TIDAK BOLEH claim "HIGH" tanpa PoC test pass
    - Model TIDAK BOLEK claim "MEDIUM" tanpa slither/semgrep detect
    - audit_gate.sh adalah HAKIM AKHIR - semua finding harus lewat gate

Usage:
    python3 confidence_scorer.py <finding_json>
    python3 confidence_scorer.py --verify <poc_test_result> <slither_result>
"""

import json
import sys
import os
from dataclasses import dataclass
from enum import Enum
from typing import Optional, List

class Confidence(Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NONE = "NONE"  # Tidak cukup bukti

@dataclass
class FindingEvidence:
    """Evidence yang diperlukan untuk setiap finding"""
    poc_test_pass: bool = False      # forge test pass?
    poc_test_output: str = ""        # raw output dari forge test
    slither_detect: bool = False     # slither detect finding ini?
    slither_output: str = ""         # raw output dari slither
    semgrep_detect: bool = False     # semgrep detect finding ini?
    semgrep_output: str = ""         # raw output dari semgrep
    on_chain_evidence: bool = False  # ada bukti on-chain?
    on_chain_tx: str = ""            # tx hash jika ada
    manual_review: bool = False      # cuma manual review?
    manual_notes: str = ""           # catatan manual

@dataclass
class ConfidenceResult:
    """Result dari confidence scoring"""
    confidence: Confidence
    score: int  # 0-100
    reasons: List[str]
    evidence: FindingEvidence
    verdict: str  # "CLAIMABLE" atau "INSUFFICIENT"

def calculate_confidence(evidence: FindingEvidence) -> ConfidenceResult:
    """
    Hitung confidence score berdasarkan evidence.

    Scoring:
        PoC test pass     = +50 points (satu-satunya cara dapat HIGH)
        Slither detect    = +25 points
        Semgrep detect    = +15 points
        On-chain evidence = +10 points (boost, bukan base)
        Manual review     = +0 points (base LOW, tapi required)

    Thresholds:
        HIGH   = score >= 50 DAN poc_test_pass = True
        MEDIUM = score >= 30 DAN (slither_detect ATAU semgrep_detect)
        LOW    = score >= 0 DAN manual_review = True
        NONE   = score < 0 atau gak ada evidence sama sekali
    """

    score = 0
    reasons = []

    # PoC test - paling penting
    if evidence.poc_test_pass:
        score += 50
        reasons.append("PoC test PASS (+50)")
    else:
        reasons.append("PoC test: NOT PASSED")

    # Static analysis
    if evidence.slither_detect:
        score += 25
        reasons.append("Slither detect (+25)")
    if evidence.semgrep_detect:
        score += 15
        reasons.append("Semgrep detect (+15)")

    # On-chain evidence (boost)
    if evidence.on_chain_evidence:
        score += 10
        reasons.append("On-chain evidence (+10)")

    # Manual review (base requirement)
    if evidence.manual_review:
        reasons.append("Manual review: done")

    # Determine confidence level
    if evidence.poc_test_pass and score >= 50:
        confidence = Confidence.HIGH
        verdict = "CLAIMABLE"
    elif (evidence.slither_detect or evidence.semgrep_detect):
        confidence = Confidence.MEDIUM
        verdict = "CLAIMABLE"
    elif evidence.manual_review:
        confidence = Confidence.LOW
        verdict = "CLAIMABLE_WITH_CAVEAT"
    else:
        confidence = Confidence.NONE
        verdict = "INSUFFICIENT_EVIDENCE"

    return ConfidenceResult(
        confidence=confidence,
        score=score,
        reasons=reasons,
        evidence=evidence,
        verdict=verdict
    )

def format_report(result: ConfidenceResult, finding_name: str) -> str:
    """Format confidence report untuk display"""
    lines = [
        "=" * 50,
        f"CONFIDENCE REPORT: {finding_name}",
        "=" * 50,
        f"",
        f"Confidence: {result.confidence.value}",
        f"Score: {result.score}/100",
        f"Verdict: {result.verdict}",
        f"",
        "Evidence:",
    ]

    for r in result.reasons:
        lines.append(f"  - {r}")

    lines.append("")
    lines.append("Rules:")
    lines.append("  HIGH   = PoC test pass (forge test)")
    lines.append("  MEDIUM = Static analysis detect (slither/semgrep)")
    lines.append("  LOW    = Manual review only")
    lines.append("  NONE   = Insufficient evidence - CANNOT CLAIM")
    lines.append("")

    if result.verdict == "INSUFFICIENT_EVIDENCE":
        lines.append("!! FINDING TIDAK BISA DI-CLAIM !!")
        lines.append("Butuh minimal:")
        lines.append("  - PoC test yang pass untuk HIGH")
        lines.append("  - Slither/Semgrep detect untuk MEDIUM")
        lines.append("  - Manual review untuk LOW")
    elif result.confidence == Confidence.LOW:
        lines.append("NOTE: LOW confidence - perlu verifikasi lebih lanjut")
        lines.append("Jangan claim sebagai confirmed vulnerability")

    return "\n".join(lines)

# ============================================================
#                    CLI INTERFACE
# ============================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 confidence_scorer.py --check <finding.json>")
        print("  python3 confidence_scorer.py --quick <poc_pass> <slither> <semgrep>")
        print()
        print("Quick check format:")
        print("  python3 confidence_scorer.py --quick true false false")
        print("  → Returns: HIGH confidence (PoC passed)")
        sys.exit(1)

    if sys.argv[1] == "--quick":
        # Quick check dari command line
        poc = sys.argv[2].lower() == "true" if len(sys.argv) > 2 else False
        slither = sys.argv[3].lower() == "true" if len(sys.argv) > 3 else False
        semgrep = sys.argv[4].lower() == "true" if len(sys.argv) > 4 else False

        evidence = FindingEvidence(
            poc_test_pass=poc,
            slither_detect=slither,
            semgrep_detect=semgrep,
            manual_review=True
        )
        result = calculate_confidence(evidence)
        print(format_report(result, "Quick Check"))

    elif sys.argv[1] == "--check":
        # Load finding dari JSON
        with open(sys.argv[2]) as f:
            data = json.load(f)
        evidence = FindingEvidence(**data.get("evidence", {}))
        result = calculate_confidence(evidence)
        print(format_report(result, data.get("name", "Unknown")))
