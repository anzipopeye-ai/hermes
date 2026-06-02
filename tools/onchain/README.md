# BSC Target Pipeline (Handoff)
## File
- `bsc_target_pipeline.sh`
## Tujuan
Shortlist target BSC DeFi yang lebih valid untuk audit:
1. tarik data protocol dari DefiLlama
2. filter TVL + kategori prioritas
3. rank candidate
4. optional verifikasi source code via Etherscan V2 (`chainid=56`)
## Cara pakai (Codespaces/Linux)
```bash
chmod +x bsc_target_pipeline.sh
./bsc_target_pipeline.sh 200000 3000000 25
```
Dengan verifikasi source:
```bash
export ETHERSCAN_API_KEY="YOUR_KEY"
./bsc_target_pipeline.sh 200000 3000000 25
```
## Output
Script membuat folder:
- `artifacts/target_discovery/candidates.json`
- `artifacts/target_discovery/candidates.md`
- `artifacts/target_discovery/verified_contracts.csv` (jika API key tersedia)
## Lanjut ke audit
Ambil kandidat dengan prioritas tinggi + verified source, lalu jalankan pipeline audit:
1. `fetch_source.py`
2. `bscscan_query.py`
3. `analyze_contracts.py`
4. `proxy_checker.py`
5. `forge test --match-path exploit_suite/P_ExploitPatterns.t.sol`
6. `forge test --match-path exploit_suite/P_InvariantTemplate.t.sol`
7. `trace_simulator.py`
8. `bash tools/audit_gate.sh`