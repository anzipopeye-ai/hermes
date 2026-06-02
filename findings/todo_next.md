# TODO Next — Morpho Protocol Audit

## Priority 1: Unblock PoC Execution

- [ ] Fix git submodule SSH → HTTPS: `git config url."https://github.com/".insteadOf "git@github.com:"`
- [ ] Run `git submodule update --init --recursive` in vault-v2, metamorpho, public-allocator, bundler3
- [ ] Write and run Foundry PoC test for Finding 1 (allocator freeze)
- [ ] Write and run Foundry PoC test for Finding 2 (forceDeallocate)

## Priority 2: Deep Analysis

- [ ] VaultV2 timelock: trace submit → execute → abdicate edge cases
- [ ] MetaMorpho supply queue: can allocator front-run deposits by reordering queue?
- [ ] Bundler3 reenter: is callbackHash predictable? can attacker manipulate reenterHash?
- [ ] Morpho Blue liquidation: bad debt socialization edge cases
- [ ] Oracle manipulation: can collateralPrice be manipulated in liquidation?

## Priority 3: Additional Checks

- [ ] Run Mythril on vault-v2 source (if buildable)
- [ ] Run semgrep with custom rules for DeFi patterns
- [ ] Check for known issues in previous audits: `bundler3/audits/`, `metamorpho/audits/`
- [ ] Review Certora specs: `bundler3/certora/`, `morpho-blue/certora/`

## Priority 4: Report Quality

- [ ] Add gas optimization findings if any
- [ ] Verify severity ratings against Cantina's criteria
- [ ] Check for duplicate findings vs previous audits
- [ ] Add edge case analysis for each finding
