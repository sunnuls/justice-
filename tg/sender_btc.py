# sender_btc.py — sweep BTC через bit (чистый Python, без bitcoinlib)
import requests
from bit import Key
from bit.format import bytes_to_wif

def _btc_balance_sat(addr: str) -> int:
    try:
        r = requests.get(
            f"https://api.blockcypher.com/v1/btc/main/addrs/{addr}/balance",
            timeout=10
        ).json()
        return int(r.get("confirmed_balance", 0))
    except Exception:
        return 0

def send_btc(private_key_hex: str, to_address: str, witness_type: str = "segwit") -> dict:
    """
    Забирает всё с funded BTC адреса (segwit или legacy — сам найдёт)
    и шлёт на to_address минус комиссия.
    """
    try:
        wif = bytes_to_wif(bytes.fromhex(private_key_hex), compressed=True)
        key = Key(wif)
        seg, leg = key.segwit_address, key.address
        print(f"[BTC] bit addresses: segwit={seg} legacy={leg}")

        funded = None
        for a in (seg, leg):
            b = _btc_balance_sat(a)
            print(f"[BTC] {a}: {b} sat")
            if b > 0:
                funded = (a, b)
                break

        if not funded:
            return {"status": "error", "message": "Нет баланса ни на segwit, ни на legacy адресе"}

        addr, bal_sat = funded

        if bal_sat <= 2000:
            return {"status": "error", "message": f"Баланс {bal_sat} sat слишком мал для отправки"}

        out_sat = bal_sat - 1500   # буфер под комиссию
        txid = key.send([(to_address, out_sat, 'satoshi')], fee=2)

        return {
            "status": "ok",
            "txid": txid,
            "amount": out_sat / 1e8,
            "explorer": f"https://blockchain.info/tx/{txid}",
            "from": addr,
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": str(e)}