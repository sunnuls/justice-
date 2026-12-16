# scanner.py — сканирование балансов через Etherscan API
import requests
import config
from web3 import Web3

w3 = Web3(Web3.HTTPProvider(config.EVM_RPC_URL))

def get_all_balances(address: str) -> list:
    """
    Возвращает список: [{"symbol": "ETH", "balance": 1.23, "contract": None, "decimals": 18}, ...]
    """
    results = []
    
    # 1. Native ETH баланс
    try:
        balance_wei = w3.eth.get_balance(address)
        balance_eth = float(w3.from_wei(balance_wei, 'ether'))
        if balance_eth > 0:
            results.append({
                "symbol": "ETH",
                "balance": balance_eth,
                "contract": None,
                "decimals": 18
            })
    except Exception as e:
        print(f"[!] ETH balance error: {e}")
    
    # 2. Все ERC20 через Etherscan balancemulti
    try:
        url = "https://api.etherscan.io/api"
        params = {
            "module": "account",
            "action": "balancemulti",
            "address": address,
            "tag": "latest",
            "apikey": config.ETHERSCAN_API_KEY
        }
        resp = requests.get(url, params=params, timeout=10).json()
        
        if resp.get("status") == "1":
            for token in resp.get("result", []):
                contract = token.get("contractAddress", "")
                symbol = config.KNOWN_TOKENS.get(contract.lower(), token.get("contractName", "???"))
                decimals = int(token.get("tokenDecimal", 18))
                raw_balance = int(token.get("balance", 0))
                balance = raw_balance / (10 ** decimals)
                
                if balance > 0:
                    results.append({
                        "symbol": symbol.upper(),
                        "balance": balance,
                        "contract": Web3.to_checksum_address(contract),
                        "decimals": decimals
                    })
    except Exception as e:
        print(f"[!] Etherscan scan error: {e}")
    
    return results

def get_token_balance(address: str, contract: str, decimals: int) -> float:
    """Перечитать баланс конкретного токена (свежие данные)."""
    try:
        contract_addr = Web3.to_checksum_address(contract)
        abi = [{"constant":True,"inputs":[{"name":"_owner","type":"address"}],"name":"balanceOf","outputs":[{"name":"balance","type":"uint256"}],"type":"function"}]
        token = w3.eth.contract(address=contract_addr, abi=abi)
        raw = token.functions.balanceOf(Web3.to_checksum_address(address)).call()
        return raw / (10 ** decimals)
    except:
        return 0.0