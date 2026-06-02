import subprocess, json

# Fetch source code of the larger contracts
targets = [
    ("BSTT", "0x5f9b380c54f50992460fa9440164605e117e8f03"),
    ("CHON", "0x97dd8ae9b12231eee7bd5addfbeae29810a7a3a0"),
    ("AAOI", "0xee09a1632f4209f8a5d79454ecead80e853cb35e"),
    ("人生百年", "0x0fcbef3fb34f3111befd2453fd63d9b6c812ffff"),
    ("安交所", "0x37693c4b1a54f6b0f8265fcf2d9eda47924d7896"),
    ("Custom_ERC20", "0x4ed70b8981e4d5478c66a2f59c12ec9a55c96e21"),
]

for name, addr in targets:
    print(f"\n{'='*60}")
    print(f"  {name} — {addr}")
    print(f"{'='*60}")
    # Use cast to get source
    result = subprocess.run(
        ["cast", "source", addr, "--chain", "bsc", "--etherscan-api-key", "9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode == 0:
        src = result.stdout
        print(f"Lines: {len(src.splitlines())}")
        print(f"Size: {len(src)} chars")
        # Save to file
        with open(f"targets/{name.replace(' ','_')}.sol", "w") as f:
            f.write(src)
        # Quick analysis: look for interesting patterns
        patterns = {
            "external/public functions": [],
            "payable": [],
            "selfdestruct": [],
            "delegatecall": [],
            "assembly": [],
            "nonReentrant": [],
            "onlyOwner": [],
            "admin": [],
            "mint": [],
            "burn": [],
            "fee": [],
            "tax": [],
            "blacklist": [],
            "whitelist": [],
            "pause": [],
            "transferOwnership": [],
        }
        for line in src.splitlines():
            for pat in patterns:
                if pat.lower() in line.lower():
                    patterns[pat].append(line.strip()[:120])
        
        print("\n  KEY PATTERNS FOUND:")
        for pat, matches in patterns.items():
            if matches:
                print(f"    [{pat}]: {len(matches)} matches")
                for m in matches[:3]:
                    print(f"      - {m}")
    else:
        print(f"  ERROR: {result.stderr[:200]}")

