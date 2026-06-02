# BUG-BOUNTY TOOLS

## Struktur

```
tools/
├── onchain/                    # Smart contract & DeFi hunting
│   ├── pipeline.sh             # Main BSC hunting pipeline
│   ├── audit_gate.sh           # Quality gate (hakim akhir)
│   ├── confidence_scorer.py    # Scoring system for findings
│   ├── bscscan_*.py/sh         # BSCScan API queries
│   ├── bsc_target_pipeline.sh  # BSC target discovery
│   ├── bsc_comprehensive.py    # Comprehensive BSC scan
│   ├── bsc_deep_scan.py        # Deep contract analysis
│   ├── analyze_contracts.py    # Contract source analyzer
│   ├── fetch_source.py         # Fetch verified source
│   ├── proxy_checker.py        # Proxy pattern detection
│   ├── trace_simulator.py      # Tx trace simulation
│   ├── rpc_config.sh           # RPC endpoints config
│   ├── contract_interaction/   # Direct contract interaction
│   │   ├── call_simulator.py   # Simulate function calls
│   │   ├── calldata_encoder.py # Encode calldata
│   │   ├── interface.py        # ABI interface parser
│   │   ├── mainnet_fork.py     # Fork-based testing
│   │   ├── permission_checker.py # Access control audit
│   │   ├── state_reader.py     # Read contract state
│   │   └── quick_fork.sh       # Quick anvil fork
│   ├── exploit_suite/          # Foundry exploit templates
│   │   ├── P_ExploitPatterns.t.sol
│   │   └── P_InvariantTemplate.t.sol
│   └── testnet/                # Testnet playground
│       ├── block_scanner.py
│       ├── contract_analyzer.py
│       ├── defi_detector.py
│       └── hunt_pipeline.py
│
├── web/                        # Web app hunting (judol, dll)
│   ├── web_hunter.py           # Target discovery (Exa+Firecrawl)
│   └── sqlmap-dev/             # SQL injection (custom build)
│
├── GUIDE-smart-contract.md     # Smart contract hunting guide
├── GUIDE-target.md             # Target selection strategy
└── GUIDE-anti-blocker.md       # Anti-blocker techniques
```

## Quick Reference

### Onchain Pipeline
```bash
# Full pipeline: target → scan → score → gate
tools/onchain/pipeline.sh <target_address>

# Just score existing findings
tools/onchain/confidence_scorer.py --input findings.json

# Gate check (pass/fail)
tools/onchain/audit_gate.sh <findings_dir>
```

### Web Hunting
```bash
# Discover targets
tools/web/web_hunter.py --tld .xyz,.top,.online --query "judi online"

# SQLi test
python3 tools/web/sqlmap-dev/sqlmap.py -u "https://target.com/page?id=1"
```

## Related Skills (Hermes)
- `bsc-smart-contract-audit` — Full BSC pipeline
- `web-hunting-workflow` — Web target hunting
- `webapp-bug-bounty` — Web app bug bounty
- `waf-bypass-workflow` — WAF bypass techniques
- `amd-cloud-tools` — Cloud credit automation tools

## Findings
- Smart contract: `/workspaces/BUG-BOUNTY/findings/`
- Web judol: `/workspaces/BUG-BOUNTY/recon/`
