#!/usr/bin/env python3
"""
Testnet Hunter Pipeline
Main pipeline for autonomous testnet DeFi hunting:
1. Scan blocks for active contracts
2. Analyze top contracts
3. Detect DeFi patterns & vulnerabilities
4. Generate actionable intel
"""

import json
import subprocess
import sys
import os
import argparse
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).parent
OUTPUT_DIR = Path(__file__).parent.parent.parent / "testnet_results"

# Chain configs
CHAINS = {
    "sepolia": {
        "rpc": os.environ.get("SEPOLIA_RPC", "https://ethereum-sepolia-rpc.publicnode.com"),
        "chain_id": 11155111,
        "name": "Ethereum Sepolia",
        "explorer": "https://sepolia.etherscan.io",
    },
    "base_sepolia": {
        "rpc": os.environ.get("BASE_SEPOLIA_RPC", "https://sepolia.base.org"),
        "chain_id": 84532,
        "name": "Base Sepolia",
        "explorer": "https://sepolia.basescan.org",
    },
}

def run_tool(script, args):
    """Run a tool script"""
    cmd = [sys.executable, str(TOOLS_DIR / script)] + args
    result = subprocess.run(cmd, capture_output=False, text=True, timeout=300)
    return result.returncode == 0

def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return None

def save_json(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def phase1_scan(chain, blocks=10, min_calls=2):
    """Phase 1: Scan blocks for active contracts"""
    print(f"\n{'='*60}")
    print(f"PHASE 1: BLOCK SCANNING ({chain})")
    print(f"{'='*60}")
    
    config = CHAINS[chain]
    output_file = OUTPUT_DIR / f"{chain}_contracts.json"
    
    args = [
        "-b", str(blocks),
        "-m", str(min_calls),
        "-o", str(output_file),
    ]
    
    os.environ["SEPOLIA_RPC"] = config["rpc"]
    os.environ["CHAIN"] = chain
    
    success = run_tool("block_scanner.py", args)
    
    if success:
        data = load_json(output_file)
        if data:
            print(f"\n✅ Found {len(data.get('contracts', []))} active contracts")
            return data.get("contracts", [])
    
    print("❌ Scanning failed")
    return []

def phase2_analyze(contracts, chain, top_n=10):
    """Phase 2: Analyze top contracts"""
    print(f"\n{'='*60}")
    print(f"PHASE 2: CONTRACT ANALYSIS (top {top_n})")
    print(f"{'='*60}")
    
    config = CHAINS[chain]
    analyses = []
    
    for i, contract in enumerate(contracts[:top_n], 1):
        addr = contract["address"]
        print(f"\n[{i}/{min(top_n, len(contracts))}] Analyzing {addr[:20]}...")
        
        output_file = OUTPUT_DIR / f"{chain}_analysis_{addr[:10]}.json"
        
        args = [
            addr,
            "-c", chain,
            "-r", config["rpc"],
            "-o", str(output_file),
        ]
        
        success = run_tool("contract_analyzer.py", args)
        
        if success:
            analysis = load_json(output_file)
            if analysis:
                analyses.append(analysis)
    
    print(f"\n✅ Analyzed {len(analyses)} contracts")
    return analyses

def phase3_detect(analyses, chain):
    """Phase 3: Detect DeFi vulnerabilities"""
    print(f"\n{'='*60}")
    print(f"PHASE 3: DEFI VULNERABILITY DETECTION")
    print(f"{'='*60}")
    
    config = CHAINS[chain]
    all_findings = []
    
    for analysis in analyses:
        addr = analysis.get("address")
        if not analysis.get("is_contract"):
            continue
        
        print(f"\nScanning {addr[:20]}...")
        
        output_file = OUTPUT_DIR / f"{chain}_vulns_{addr[:10]}.json"
        
        args = [
            addr,
            "-r", config["rpc"],
            "-o", str(output_file),
        ]
        
        success = run_tool("defi_detector.py", args)
        
        if success:
            report = load_json(output_file)
            if report and report.get("findings"):
                all_findings.append({
                    "address": addr,
                    "findings": report["findings"],
                    "risk_summary": report.get("risk_summary", {}),
                })
    
    print(f"\n✅ Found {sum(len(f['findings']) for f in all_findings)} vulnerability patterns")
    return all_findings

def phase4_report(contracts, analyses, findings, chain):
    """Phase 4: Generate final report"""
    print(f"\n{'='*60}")
    print(f"PHASE 4: GENERATING REPORT")
    print(f"{'='*60}")
    
    config = CHAINS[chain]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = OUTPUT_DIR / f"{chain}_report_{timestamp}.json"
    
    report = {
        "chain": chain,
        "chain_id": config["chain_id"],
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "contracts_scanned": len(contracts),
            "contracts_analyzed": len(analyses),
            "vulnerability_findings": len(findings),
            "high_risk": sum(f["risk_summary"].get("high", 0) for f in findings),
            "medium_risk": sum(f["risk_summary"].get("medium", 0) for f in findings),
        },
        "top_contracts": [
            {
                "address": c["address"],
                "calls": c["total_calls"],
                "patterns": c.get("patterns", []),
            }
            for c in contracts[:20]
        ],
        "analyses": [
            {
                "address": a["address"],
                "bytecode_size": a.get("bytecode_size", 0),
                "is_proxy": bool(a.get("proxy")),
                "classification": a.get("classification", []),
                "function_count": len(a.get("decoded_functions", [])),
            }
            for a in analyses
        ],
        "findings": findings,
    }
    
    save_json(report, report_file)
    
    # Also generate markdown summary
    md_file = OUTPUT_DIR / f"{chain}_report_{timestamp}.md"
    with open(md_file, "w") as f:
        f.write(f"# Testnet Hunting Report: {config['name']}\n\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"**Chain:** {chain} (ID: {config['chain_id']})\n\n")
        
        f.write(f"## Summary\n\n")
        f.write(f"- Contracts Scanned: {report['summary']['contracts_scanned']}\n")
        f.write(f"- Contracts Analyzed: {report['summary']['contracts_analyzed']}\n")
        f.write(f"- Vulnerability Findings: {report['summary']['vulnerability_findings']}\n")
        f.write(f"- High Risk: {report['summary']['high_risk']}\n")
        f.write(f"- Medium Risk: {report['summary']['medium_risk']}\n\n")
        
        if findings:
            f.write(f"## Findings\n\n")
            for finding in findings:
                f.write(f"### {finding['address'][:20]}...\n\n")
                for vuln in finding["findings"]:
                    risk = vuln["risk"]
                    f.write(f"- **[{risk}] {vuln['type']}**: {vuln['description']}\n")
                    for func in vuln.get("matched_functions", []):
                        f.write(f"  - `{func['selector']}` → {func['name']}\n")
                f.write("\n")
        
        f.write(f"## Top Active Contracts\n\n")
        f.write(f"| Address | Calls | Patterns |\n")
        f.write(f"|---------|-------|----------|\n")
        for c in report["top_contracts"][:10]:
            patterns = ", ".join(c["patterns"]) if c["patterns"] else "unknown"
            f.write(f"| {c['address'][:20]}... | {c['calls']} | {patterns} |\n")
    
    print(f"\n📄 Report saved to:")
    print(f"   JSON: {report_file}")
    print(f"   MD:   {md_file}")
    
    return report

def main():
    parser = argparse.ArgumentParser(description="Testnet DeFi Hunting Pipeline")
    parser.add_argument("-c", "--chain", default="sepolia", choices=["sepolia", "base_sepolia", "both"])
    parser.add_argument("-b", "--blocks", type=int, default=10, help="Blocks to scan")
    parser.add_argument("-n", "--top", type=int, default=10, help="Top N contracts to analyze")
    parser.add_argument("-m", "--min-calls", type=int, default=2, help="Min calls to include")
    parser.add_argument("--skip-scan", action="store_true", help="Skip scanning, use existing data")
    parser.add_argument("--skip-analysis", action="store_true", help="Skip analysis phase")
    args = parser.parse_args()
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    chains = ["sepolia", "base_sepolia"] if args.chain == "both" else [args.chain]
    
    for chain in chains:
        print(f"\n{'#'*60}")
        print(f"# HUNTING ON: {CHAINS[chain]['name']}")
        print(f"{'#'*60}")
        
        # Phase 1: Scan
        if args.skip_scan:
            data = load_json(OUTPUT_DIR / f"{chain}_contracts.json")
            contracts = data.get("contracts", []) if data else []
            print(f"Using existing scan data: {len(contracts)} contracts")
        else:
            contracts = phase1_scan(chain, args.blocks, args.min_calls)
        
        if not contracts:
            print(f"No contracts found on {chain}, skipping...")
            continue
        
        # Phase 2: Analyze
        if args.skip_analysis:
            analyses = []
            for f in OUTPUT_DIR.glob(f"{chain}_analysis_*.json"):
                a = load_json(f)
                if a:
                    analyses.append(a)
            print(f"Using existing analysis data: {len(analyses)} contracts")
        else:
            analyses = phase2_analyze(contracts, chain, args.top)
        
        # Phase 3: Detect
        findings = phase3_detect(analyses, chain)
        
        # Phase 4: Report
        report = phase4_report(contracts, analyses, findings, chain)
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"HUNTING COMPLETE: {CHAINS[chain]['name']}")
        print(f"{'='*60}")
        print(f"Contracts scanned: {report['summary']['contracts_scanned']}")
        print(f"Findings: {report['summary']['vulnerability_findings']}")
        print(f"High risk: {report['summary']['high_risk']}")
        print(f"Medium risk: {report['summary']['medium_risk']}")

if __name__ == "__main__":
    main()
