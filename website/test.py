from web3 import Web3

ganache_url = "http://127.0.0.1:8545"
w3 = Web3(Web3.HTTPProvider(ganache_url))

account = w3.eth.account.from_key("0x659a43eac77061fede3c2f51df0d3bb90512ee17f2b2683721304aad4a38b927") # Replace YOUR_PRIVATE_KEY
nonce = w3.eth.get_transaction_count(account.address)

tx = {
    'to': '0x0000000000000000000000000000000000000000',
    'gas': 21000,
    'gasPrice': w3.eth.gas_price,
    'nonce': nonce,
    'value': 0
}

signed_tx = account.sign_transaction(tx)
tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction) # This is the line we're testing!

print(tx_hash.hex())