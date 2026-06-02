#!/usr/bin/env python3
import urllib.request, json, sys, os

contracts = [
    ("LISTA_BSC_StableSwapFactory", "0xDE9c8E1536989d8c3817afDabC37C0fb44cB49b4"),
    ("LISTA_BSC_SmartProvider_slisBNB", "0xC3be83DE4b19aFC4F6021Ea5011B75a3542024dE"),
]

API_KEY = "9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
BASE = "/workspaces/BUG-BOUNTY/targets"

for name, addr in contracts:
    print(f"\n{'='*60}")
    print(f"CONTRACT: {name}")
    print(f"ADDRESS:  {addr}")
    print(f"{'='*60}")
    
    url = f"https://api.etherscan.io/v2/api?chainid=56&module=contract&action=getsourcecode&address={addr}&apikey={API_KEY}"
    try:
        req = urllib.request.urlopen(url, timeout=30)
        raw = req.read().decode()
        data = json.loads(raw)
    except Exception as e:
        print(f"ERROR fetching: {e}")
        continue
    
    r = data.get('result', [{}])[0]
    
    contract_name = r.get('ContractName', 'Unknown')
    compiler = r.get('CompilerVersion', 'Unknown')
    proxy = r.get('Proxy', '0')
    impl = r.get('Implementation', '')
    src = r.get('SourceCode', '')
    
    print(f"ContractName:     {contract_name}")
    print(f"CompilerVersion:  {compiler}")
    print(f"Proxy:            {proxy}")
    print(f"Implementation:   {impl}")
    print(f"SourceCode len:   {len(src)}")
    
    # Save source
    outdir = os.path.join(BASE, name)
    os.makedirs(outdir, exist_ok=True)
    
    # Try to parse as multi-file JSON
    sources = {}
    if src.startswith('{{'):
        try:
            parsed = json.loads(src[1:-1])
            sources = parsed.get('sources', {})
        except:
            sources = {}
    elif src.startswith('{'):
        try:
            parsed = json.loads(src)
            sources = parsed.get('sources', {})
        except:
            sources = {}
    
    if sources:
        print(f"Multi-file contract: {len(sources)} files")
        total_lines = 0
        for fname, fdata in sources.items():
            code = fdata.get('content', '')
            lines = code.count('\n') + 1
            total_lines += lines
            safe_name = fname.replace('/', '_').replace(' ', '_')
            fpath = os.path.join(outdir, safe_name)
            with open(fpath, 'w') as f:
                f.write(code)
            print(f"  {fname}: {lines} lines")
        print(f"Total lines: {total_lines}")
    elif src:
        lines = src.count('\n') + 1
        print(f"Single file: {lines} lines")
        with open(os.path.join(outdir, f"{contract_name}.sol"), 'w') as f:
            f.write(src)
    else:
        print("No source code available (likely unverified or proxy)")
    
    # Also save the full API response
    with open(os.path.join(outdir, "api_response.json"), 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"Saved to {outdir}/")
