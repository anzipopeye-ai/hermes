#!/usr/bin/env python3
"""
DeFi Pattern Detector
Detects common DeFi vulnerability patterns in contracts:
- Reentrancy risks
- Flash loan attack surfaces
- Oracle manipulation points
- Access control issues
- Integer overflow/underflow
"""

import json
import subprocess
import sys
import os

RPC = os.environ.get("SEPOLIA_RPC", "https://ethereum-sepolia-rpc.publicnode.com")

def cast_cmd(args, rpc=None):
    cmd = ["cast"] + args + ["--rpc-url", rpc or RPC]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.stdout.strip()
    except:
        return None

def decode_selector(selector):
    result = cast_cmd(["4byte", selector])
    if result:
        return result.split("\n")[0]
    return "unknown"

# Known vulnerability patterns by function signature
VULN_PATTERNS = {
    # Reentrancy risks
    "reentrancy": {
        "patterns": [
            "0x6e553f65",  # deposit(uint256,address)
            "0x2e1a7d4d",  # withdraw(uint256)
            "0x69328dec",  # withdraw(uint256,address)
            "0xdb006a75",  # redeem(uint256)
            "0x095ea7b3",  # approve(address,uint256)
        ],
        "risk": "HIGH",
        "description": "Functions that modify state before external calls"
    },
    
    # Flash loan attack surface
    "flash_loan": {
        "patterns": [
            "0xab9c4b5d",  # flashLoan(address,address[],uint256[],uint256[],address,bytes,uint16)
            "0x5cffe9de",  # safeExecute(bytes)
            "0x1249c58b",  # mint(uint256)
            "0xa0712d68",  # mint(uint256)
        ],
        "risk": "MEDIUM",
        "description": "Flash loan callbacks or arbitrary execution"
    },
    
    # Oracle manipulation
    "oracle": {
        "patterns": [
            "0x9dc29fac",  # burn(address,uint256)
            "0x40c10f19",  # mint(address,uint256)
            "0xf2fde38b",  # transferOwnership(address)
            "0x8da5cb5b",  # owner()
        ],
        "risk": "MEDIUM",
        "description": "Price oracle dependencies or admin mint/burn"
    },
    
    # Access control
    "access_control": {
        "patterns": [
            "0xf2fde38b",  # transferOwnership(address)
            "0x8da5cb5b",  # owner()
            "0x70a08231",  # balanceOf(address)
            "0xdd62ed3e",  # allowance(address,address)
        ],
        "risk": "HIGH",
        "description": "Ownership transfer or role management"
    },
    
    # Token mint/burn (supply manipulation)
    "supply_manipulation": {
        "patterns": [
            "0x40c10f19",  # mint(address,uint256)
            "0x9dc29fac",  # burn(address,uint256)
            "0xa0712d68",  # mint(uint256)
            "0x2ef6f1ab",  # mint((address,address,address,uint256,uint256))
            "0xc6c3bbe6",  # mint(address,address,uint256)
        ],
        "risk": "HIGH",
        "description": "Token supply can be manipulated"
    },
    
    # Bridge risks
    "bridge": {
        "patterns": [
            "0x2ef6f1ab",  # mint((address,address,address,uint256,uint256))
            "0xabd31150",  # supplyToBacking(uint256,uint256)
            "0xcd2e9866",  # totalBridgedOut()
            "0x8b9e4f93",  # bridgeTokens(address,uint256,uint32)
        ],
        "risk": "HIGH",
        "description": "Cross-chain bridge with minting capability"
    },
    
    # Upgradeable proxy
    "upgradeable": {
        "patterns": [
            "0x3659cfe6",  # upgradeTo(address)
            "0xf2fde38b",  # transferOwnership(address)
            "0x8da5cb5b",  # owner()
        ],
        "risk": "MEDIUM",
        "description": "Contract can be upgraded"
    },
}

def detect_vulnerabilities(selectors):
    """Detect vulnerability patterns from function selectors"""
    findings = []
    
    for vuln_type, config in VULN_PATTERNS.items():
        matched = []
        for sel in selectors:
            if sel in config["patterns"]:
                name = decode_selector(sel)
                matched.append({"selector": sel, "name": name})
        
        if matched:
            findings.append({
                "type": vuln_type,
                "risk": config["risk"],
                "description": config["description"],
                "matched_functions": matched,
            })
    
    return findings

def analyze_transaction_risk(tx_data):
    """Analyze a single transaction for risk patterns"""
    risks = []
    
    to = tx_data.get("to")
    value = tx_data.get("value", 0)
    input_data = tx_data.get("input", "0x")
    
    # High value transfer
    if value > 1e18:  # > 1 ETH
        risks.append(f"HIGH_VALUE: {value/1e18:.2f} ETH")
    
    # Large calldata (possible exploit payload)
    if len(input_data) > 1000:
        risks.append(f"LARGE_CALLDATA: {len(input_data)} bytes")
    
    # Known dangerous functions
    if len(input_data) >= 10:
        selector = input_data[:10]
        dangerous = {
            "0x128acb08": "SWAP: Token swap",
            "0x022c0d9f": "SWAP: Pool swap",
            "0xa9059cbb": "TRANSFER: Token transfer",
            "0x23b872dd": "TRANSFER_FROM: Delegated transfer",
            "0x095ea7b3": "APPROVE: Token approval",
            "0x38ed1739": "SWAP: DEX swap",
            "0x7ff36ab5": "SWAP: ETH to tokens",
        }
        if selector in dangerous:
            risks.append(f"FUNCTION: {dangerous[selector]}")
    
    return risks

def scan_mempool_for_exploits(rpc=None):
    """Scan pending transactions for potential exploit patterns"""
    print("Scanning pending transactions...")
    
    # Get pending block
    block = cast_cmd(["block", "pending", "--json"], rpc)
    if not block:
        print("Failed to get pending block")
        return []
    
    try:
        data = json.loads(block)
        txs = data.get("transactions", [])
    except:
        return []
    
    suspicious = []
    for tx in txs[:100]:  # Check first 100
        risks = analyze_transaction_risk(tx)
        if risks:
            suspicious.append({
                "hash": tx.get("hash"),
                "from": tx.get("from"),
                "to": tx.get("to"),
                "value": tx.get("value"),
                "risks": risks,
            })
    
    return suspicious

def generate_report(address, analysis, findings, output_file=None):
    """Generate a detailed analysis report"""
    report = {
        "address": address,
        "bytecode_size": analysis.get("bytecode_size", 0),
        "is_contract": analysis.get("is_contract", False),
        "proxy": analysis.get("proxy"),
        "balance_eth": analysis.get("balance_eth", 0),
        "findings": findings,
        "risk_summary": {
            "high": len([f for f in findings if f["risk"] == "HIGH"]),
            "medium": len([f for f in findings if f["risk"] == "MEDIUM"]),
            "low": len([f for f in findings if f["risk"] == "LOW"]),
        },
    }
    
    if output_file:
        with open(output_file, "w") as f:
            json.dump(report, f, indent=2)
    
    return report

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Detect DeFi vulnerability patterns")
    parser.add_argument("address", help="Contract address to analyze")
    parser.add_argument("-r", "--rpc", help="RPC URL override")
    parser.add_argument("-o", "--output", help="Output JSON file")
    parser.add_argument("--mempool", action="store_true", help="Scan mempool for suspicious txs")
    args = parser.parse_args()
    
    if args.rpc:
        global RPC
        RPC = args.rpc
    
    if args.mempool:
        suspicious = scan_mempool_for_exploits(args.rpc)
        print(f"\nFound {len(suspicious)} suspicious pending transactions")
        for tx in suspicious[:10]:
            print(f"\n  TX: {tx['hash'][:20]}...")
            print(f"  From: {tx['from'][:20]}...")
            print(f"  To: {tx['to'][:20]}...")
            for risk in tx['risks']:
                print(f"  ⚠️  {risk}")
        return
    
    # Import contract analyzer
    sys.path.insert(0, os.path.dirname(__file__))
    from contract_analyzer import analyze_contract
    
    print(f"\n{'='*60}")
    print(f"DEFI VULNERABILITY DETECTION: {args.address}")
    print(f"{'='*60}")
    
    # Analyze contract
    analysis = analyze_contract(args.address, rpc=args.rpc)
    
    if not analysis.get("is_contract"):
        print("Not a contract, skipping DeFi analysis")
        return
    
    # Get selectors
    selectors = [f["selector"] for f in analysis.get("decoded_functions", [])]
    
    # Detect vulnerabilities
    findings = detect_vulnerabilities(selectors)
    
    print(f"\n{'='*60}")
    print("VULNERABILITY FINDINGS")
    print(f"{'='*60}")
    
    if not findings:
        print("No common vulnerability patterns detected")
    else:
        for finding in findings:
            risk_icon = "🔴" if finding["risk"] == "HIGH" else "🟡" if finding["risk"] == "MEDIUM" else "🟢"
            print(f"\n{risk_icon} {finding['type'].upper()} [{finding['risk']}]")
            print(f"   {finding['description']}")
            print(f"   Matched functions:")
            for func in finding["matched_functions"]:
                print(f"     {func['selector']} → {func['name']}")
    
    # Generate report
    report = generate_report(args.address, analysis, findings, args.output)
    
    if args.output:
        print(f"\nReport saved to {args.output}")
    
    # Summary
    high = report["risk_summary"]["high"]
    medium = report["risk_summary"]["medium"]
    print(f"\n{'='*60}")
    print(f"SUMMARY: {high} HIGH, {medium} MEDIUM risk findings")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
