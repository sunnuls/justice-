# sender.py — отправка native и ERC20
from web3 import Web3
from eth_account import Account
import config

w3 = Web3(Web3.HTTPProvider(config.EVM_RPC_URL))

ERC20_ABI_TRANSFER = [
    {"constant":False,"inputs":[{"name":"_to","type":"address"},{"name":"_value","type":"uint256"}],"name":"transfer","outputs":[{"name":"","type":"bool"}],"type":"function"}
]

def send_native(from_private_key: str, to_address: str, amount_eth: float) -> dict:
    """Отправка ETH."""
    account = Account.from_key(from_private_key)
    to = Web3.to_checksum_address(to_address)
    
    balance_wei = w3.eth.get_balance(account.address)
    gas_reserve = w3.to_wei(0.001, 'ether')
    send_wei = min(w3.to_wei(amount_eth, 'ether'), balance_wei - gas_reserve)
    
    if send_wei <= 0:
        return {"status": "skip", "message": "Balance too low after gas reserve"}
    
    tx = {
        "from": account.address,
        "to": to,
        "value": send_wei,
        "nonce": w3.eth.get_transaction_count(account.address),
        "gas": 21000,
        "gasPrice": w3.eth.gas_price,
        "chainId": w3.eth.chain_id
    }
    signed = w3.eth.account.sign_transaction(tx, from_private_key)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
    
    sent_eth = float(w3.from_wei(send_wei, 'ether'))
    return {
        "status": "ok" if receipt["status"] == 1 else "error",
        "tx_hash": tx_hash.hex(),
        "amount": sent_eth
    }

def send_erc20(from_private_key: str, to_address: str, token_contract: str, amount_raw: int) -> dict:
    """Отправка ERC20 токена."""
    account = Account.from_key(from_private_key)
    to = Web3.to_checksum_address(to_address)
    token = w3.eth.contract(address=Web3.to_checksum_address(token_contract), abi=ERC20_ABI_TRANSFER)
    
    tx = token.functions.transfer(to, amount_raw).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "gasPrice": w3.eth.gas_price,
        "chainId": w3.eth.chain_id
    })
    try:
        tx["gas"] = w3.eth.estimate_gas(tx)
    except:
        tx["gas"] = 100000
    
    signed = w3.eth.account.sign_transaction(tx, from_private_key)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
    
    return {
        "status": "ok" if receipt["status"] == 1 else "error",
        "tx_hash": tx_hash.hex()
    }