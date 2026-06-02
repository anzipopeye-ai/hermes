# Testnet Hunting Tools

Autonomous DeFi hunting toolkit for testnets (Sepolia, Base Sepolia).

## Tools

### block_scanner.py
Scans recent blocks for active contract interactions.
- Finds most active contracts
- Decodes function selectors
- Detects DeFi patterns (DEX, lending, bridge, staking)

### contract_analyzer.py
Deep analysis of individual contracts.
- Bytecode analysis
- Storage layout detection
- Proxy detection (EIP-1167, EIP-1967)
- Function signature extraction

### defi_detector.py
Detects common DeFi vulnerability patterns.
- Reentrancy risks
- Flash loan attack surfaces
- Oracle manipulation points
- Access control issues
- Supply manipulation (mint/burn)
- Bridge risks

### hunt_pipeline.py
Main pipeline that runs all tools in sequence.
1. Scan blocks for active contracts
2. Analyze top contracts
3. Detect vulnerabilities
4. Generate report

## Usage

### Quick Hunt
```bash
# Hunt on Sepolia (10 blocks, top 10 contracts)
python tools/testnet/hunt_pipeline.py -c sepolia -b 10 -n 10

# Hunt on Base Sepolia
python tools/testnet/hunt_pipeline.py -c base_sepolia -b 10 -n 10

# Hunt on both chains
python tools/testnet/hunt_pipeline.py -c both -b 5 -n 5
```

### Individual Tools
```bash
# Scan blocks
python tools/testnet/block_scanner.py -b 20 -m 3

# Analyze specific contract
python tools/testnet/contract_analyzer.py 0xC959483DBa39aa9E78757139af0e9a2EDEb3f42D

# Detect vulnerabilities
python tools/testnet/defi_detector.py 0xe20534a32f9162488a90026F268a74fBE28d272D
```

### Scan Mempool
```bash
# Check pending transactions for suspicious activity
python tools/testnet/defi_detector.py dummy --mempool
```

## Output

Results saved to `/workspaces/BUG-BOUNTY/testnet_results/`:
- `{chain}_contracts.json` - Active contracts found
- `{chain}_analysis_{addr}.json` - Contract analysis
- `{chain}_vulns_{addr}.json` - Vulnerability findings
- `{chain}_report_{timestamp}.json` - Full report
- `{chain}_report_{timestamp}.md` - Markdown summary

## Environment Variables

```bash
SEPOLIA_RPC=https://ethereum-sepolia-rpc.publicnode.com
BASE_SEPOLIA_RPC=https://sepolia.base.org
```

## Approach

This toolkit follows the "hunting mandiri" approach:
- Scan → Analyze → Detect → Learn → Discard
- Keep mechanisms and tools, discard results
- Focus on experience accumulation
