# Contract Interaction Toolkit

Quick Reference:

1. Read state variable
   python interface.py read --rpc $RPC --addr $ADDR --var owner

2. Read mapping
   python interface.py read --rpc $RPC --addr $ADDR --var balanceOf --key $ADDRESS

3. Read raw storage slot
   python interface.py read --rpc $RPC --addr $ADDR --slot 0

4. Encode calldata
   python interface.py encode --sig "transfer(address,uint256)" --args "0xdead,1000"

5. Encode from ABI
   python interface.py encode --abi contract.json --func transfer --args "0xdead,1000"

6. Check permissions
   python interface.py check --abi contract.json

7. Simulate call
   python interface.py simulate --rpc $RPC --addr $ADDR --call "owner()"

8. Gas estimate
   python interface.py simulate --rpc $RPC --addr $ADDR --call "transfer(address,uint256)" --args "0xdead,1000" --estimate

9. Full scan
   python interface.py scan --abi contract.json --rpc $RPC --addr $ADDR

Requirements:
  - forge (foundry) installed
  - Python 3.8+

All scripts use `cast` under the hood — no web3.py dependency for basic ops.
