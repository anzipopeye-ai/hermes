#!/usr/bin/env python3
import urllib.request, json, os

impls = [
    ("LISTA_BSC_StableSwapFactory", "0x63dc1c139a62dea7bcc7736f9465c283dac6378d"),
    ("LISTA_BSC_SmartProvider_slisBNB", "0xddcd4f80bc3426294e03537bace884c613112d5e"),
]

API_KEY = "9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
BASE = "/workspaces/BUG-BOUNTY/targets"

for name, addr in impls:
    print(f"\n{'='*60}")
    print(f"IMPLEMENTATION for: {name}")
    print(f"ADDRESS:  {addr}")
    print(f"{'='*60}")
    
    url = f"https://api.etherscan.io/v2/api?chainid=56&module=contract&action=getsourcecode&address={addr}&apikey={API_KEY}"
    try:
        req = urllib.request.urlopen(url, timeout=30)
        raw = req.read().decode()
        data = json.loads(raw)
    except Exception as e:
        print(f"ERROR: {e}")
        continue
    
    r = data.get('result', [{}])[0]
    
    contract_name = r.get('ContractName', 'Unknown')
    compiler = r.get('CompilerVersion', 'Unknown')
    src = r.get('SourceCode', '')
    
    print(f"ContractName:     {contract_name}")
    print(f"CompilerVersion:  {compiler}")
    print(f"SourceCode len:   {len(src)}")
    
    outdir = os.path.join(BASE, name)
    os.makedirs(outdir, exist_ok=True)
    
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
        print(f"Multi-file: {len(sources)} files")
        total_lines = 0
        for fname, fdata in sources.items():
            code = fdata.get('content', '')
            lines = code.count('\n') + 1
            total_lines += lines
            safe_name = fname.replace('/', '_').replace(' ', '_')
            fpath = os.path.join(outdir, f"impl_{safe_name}")
            with open(fpath, 'w') as f:
                f.write(code)
            print(f"  {fname}: {lines} lines")
        print(f"Total lines: {total_lines}")
    elif src:
        lines = src.count('\n') + 1
        print(f"Single file: {lines} lines")
        with open(os.path.join(outdir, f"impl_{contract_name}.sol"), 'w') as f:
            f.write(src)
    
    with open(os.path.join(outdir, "impl_api_response.json"), 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"Saved to {outdir}/")
