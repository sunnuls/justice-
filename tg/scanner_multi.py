# scanner_multi.py — мультичейн скан БЕЗ web3 (чистый HTTP)
import requests
import time
import base58
import config

# ─── BTC ───
def btc_balance(addr: str) -> float:
    try:
        r = requests.get(
            f"https://api.blockcypher.com/v1/btc/main/addrs/{addr}/balance",
            timeout=10
        ).json()
        conf = int(r.get("confirmed_balance", 0))
        if conf > 0:
            return conf / 1e8
    except Exception as e:
        print(f"[!] BTC blockcypher: {e}")
    try:
        r = requests.get(
            f"https://blockchain.info/rawaddr/{addr}?limit=0",
            timeout=10
        ).json()
        return int(r.get("final_balance", 0)) / 1e8
    except Exception as e:
        print(f"[!] BTC blockchain.info: {e}")
    return 0.0

# ─── EVM через Etherscan (без web3) ───
def evm_all(addr: str) -> list:
    res = []
    base = "https://api.etherscan.io/v2/api"
    key = config.ETHERSCAN_API_KEY

    # нативный ETH
    try:
        r = requests.get(base, params={
            "module": "account", "action": "balance",
            "address": addr, "tag": "latest", "apikey": key
        }, timeout=10).json()
        wei = int(r.get("result", 0) or 0)
        if wei > 0:
            res.append({"symbol": "ETH", "balance": wei / 1e18, "contract": None,
                        "decimals": 18, "chain": "EVM", "address": addr})
            print(f"[+] ETH: {wei / 1e18}")
    except Exception as e:
        print(f"[!] ETH balance: {e}")

    # все ERC20 через историю tokentx
    try:
        r = requests.get(base, params={
            "module": "account", "action": "tokentx",
            "address": addr, "page": 1, "offset": 1000,
            "sort": "desc", "apikey": key
        }, timeout=15).json()

        rows = r.get("result", [])
        if not isinstance(rows, list):
            rows = []

        contracts = {}
        for tx in rows:
            c = (tx.get("contractAddress") or "").lower()
            if c and c not in contracts:
                contracts[c] = {
                    "symbol": tx.get("tokenSymbol", "?"),
                    "decimals": int(tx.get("tokenDecimal", 18) or 18),
                }
        print(f"[+] EVM: {len(contracts)} unique ERC20 contracts")

        for c, info in contracts.items():
            try:
                rr = requests.get(base, params={
                    "module": "account", "action": "tokenbalance",
                    "contractaddress": c, "address": addr,
                    "tag": "latest", "apikey": key
                }, timeout=5).json()
                raw = int(rr.get("result", 0) or 0)
                if raw > 0:
                    res.append({"symbol": info["symbol"], "balance": raw / (10 ** info["decimals"]),
                                "contract": c, "decimals": info["decimals"],
                                "chain": "EVM", "address": addr})
                    print(f"  ✓ {info['symbol']}: {raw / (10 ** info['decimals'])}")
                time.sleep(0.25)
            except Exception as e:
                print(f"[!] token {c}: {e}")
    except Exception as e:
        print(f"[!] Etherscan tokentx: {e}")

    return res

# ─── TRON helpers ───
def tron_balance(addr: str) -> float:
    try:
        r = requests.get(f"https://api.trongrid.io/v1/accounts/{addr}", timeout=10).json()
        data = r.get("data", [{}])[0]
        return int(data.get("balance", 0)) / 1e6
    except Exception as e:
        print(f"[!] TRX balance: {e}")
        return 0.0

def tron_addr_to_hex(addr: str) -> str:
    try:
        return base58.b58decode(addr)[:21].hex()
    except Exception as e:
        print(f"[!] addr conv: {e}")
        return None

def tron_call_contract(addr: str, contract: str, function: str, parameter: str) -> dict:
    addr_hex = tron_addr_to_hex(addr)
    contract_hex = tron_addr_to_hex(contract)
    if not addr_hex or not contract_hex:
        return {"error": "conv"}
    payload = {
        "owner_address": addr_hex,
        "contract_address": contract_hex,
        "function_selector": function,
        "parameter": parameter,
    }
    try:
        r = requests.post("https://api.trongrid.io/wallet/triggerconstantcontract",
                          json=payload, timeout=10)
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def tron_token_balance(addr: str, contract: str) -> int:
    addr_hex = tron_addr_to_hex(addr)
    if not addr_hex:
        return 0
    parameter = addr_hex[2:].rjust(64, '0')
    res = tron_call_contract(addr, contract, "balanceOf(address)", parameter)
    if "error" in res:
        return 0
    if res.get("result", {}).get("result") is not True:
        return 0
    cr = res.get("constant_result", [])
    if not cr:
        return 0
    try:
        return int(cr[0], 16)
    except Exception:
        return 0

def tron_all(addr: str) -> list:
    res = []
    trx = tron_balance(addr)
    if trx > 0:
        res.append({"symbol": "TRX", "balance": trx, "contract": None,
                    "decimals": 6, "chain": "TRON", "address": addr})

    # уникальные контракты из истории переводов
    contracts = {}
    try:
        r = requests.get(
            f"https://api.trongrid.io/v1/accounts/{addr}/transactions/trc20",
            params={"limit": 200, "order_by": "block_timestamp,desc"},
            timeout=10
        ).json()
        for tx in r.get("data", []):
            ti = tx.get("token_info", {})
            c = ti.get("address")
            if c and c not in contracts:
                contracts[c] = {"symbol": ti.get("symbol", "?"),
                                "decimals": int(ti.get("decimals", 6))}
        print(f"[+] TRON: {len(contracts)} unique TRC20 contracts")
    except Exception as e:
        print(f"[!] TRC20 history: {e}")

    for c, info in contracts.items():
        bal = tron_token_balance(addr, c)
        if bal > 0:
            res.append({"symbol": info["symbol"], "balance": bal / (10 ** info["decimals"]),
                        "contract": c, "decimals": info["decimals"],
                        "chain": "TRON", "address": addr})
            print(f"  ✓ {info['symbol']}: {bal / (10 ** info['decimals'])}")
        time.sleep(0.2)

    return res

# ─── Главный сканер ───
def scan_chain(entry: dict) -> list:
    chain = entry["chain"]
    addr = entry["address"]
    print(f"\n[SCAN] {chain}: {addr}")
    try:
        if chain == "BTC":
            bal = btc_balance(addr)
            if bal > 0:
                return [{"symbol": "BTC", "balance": bal, "contract": None,
                         "decimals": 8, "chain": "BTC", "address": addr}]
            return []
        if chain == "TRON":
            return tron_all(addr)
        if chain == "EVM":
            return evm_all(addr)
    except Exception as e:
        print(f"[!] scan_chain {chain} error: {e}")
    return []