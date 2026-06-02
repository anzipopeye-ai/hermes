#!/bin/bash
export PATH="$HOME/.foundry/bin:$PATH"
API_KEY="9XVGIPR29HVUUC4ZYBNFTX7KQKQBHUXQM3"
BSC_RPC="https://bsc-mainnet.infura.io/v3/2eb30dbe58454e4580c31e094cb60626"

echo "=== TEST BSCSCAN V2 API ==="
curl -s "https://api.bscscan.com/v2/api?chainid=56&module=contract&action=getsourcecode&address=0x145CD0d5C3dD0eF1405dCf1b4D2BCE7c611625dB&apikey=$API_KEY" | python3 -c "
import json, sys
data = json.load(sys.stdin)
result = data.get('result', [{}])
if isinstance(result, list) and result:
    r = result[0]
    name = r.get('ContractName', '?')
    compiler = r.get('CompilerVersion', '?')
    src = r.get('SourceCode', '')
    print(f'Name: {name}')
    print(f'Compiler: {compiler}')
    print(f'Source length: {len(src)}')
    if src:
        print('STATUS: VERIFIED')
    else:
        msg = r.get('Message', '')
        print(f'Message: {msg}')
"
