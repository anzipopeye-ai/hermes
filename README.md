# BUG-BOUNTY

Solo bug bounty hunting workspace — on-chain (BSC/DeFi) + web (judol, apps).

## Struktur

```
BUG-BOUNTY/
├── tools/                  # Semua tools (lihat tools/README.md)
│   ├── onchain/            # Smart contract & DeFi hunting
│   ├── web/                # Web app hunting
│   └── GUIDE-*.md          # Guides & references
│
├── findings/               # Smart contract findings & PoC
│   ├── findings.md
│   ├── Finding*_PoC.t.sol
│   └── ...
│
├── recon/                  # Web recon results
│   └── bk8reg10/           # Judol target recon
│
├── targets/                # Target contract sources
│
├── moneyfi_poc/            # Standalone PoC project
├── kairo/                  # Kairo protocol (Solana)
│
├── .env                    # API keys (BSCScan, Firecrawl, Exa)
└── .bscscan_key            # BSCScan API key
```

## Quick Start

```bash
# Onchain hunting
tools/onchain/pipeline.sh <contract_address>

# Web hunting
tools/web/web_hunter.py --tld .xyz,.top --query "target"

# Gate check
tools/onchain/audit_gate.sh findings/
```

## Skills (Hermes Agent)
- `bsc-smart-contract-audit` — Full BSC pipeline
- `web-hunting-workflow` — Web target discovery
- `webapp-bug-bounty` — Web app exploitation
- `waf-bypass-workflow` — WAF bypass
- `amd-cloud-tools` — Cloud credit automation
