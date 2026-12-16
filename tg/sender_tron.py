# sender_tron.py — отправка TRX и TRC20
from tronpy import Tron
from tronpy.keys import PrivateKey
import base58

client = Tron()

def tron_addr_to_hex(addr: str) -> str:
    """TRON base58 → hex"""
    decoded = base58.b58decode(addr)
    return decoded[:21].hex()

def send_trx(private_key_hex: str, to_address: str, amount_trx: float) -> dict:
    """Отправляет TRX"""
    try:
        priv_key = PrivateKey.fromhex(private_key_hex)
        addr = priv_key.public_key.to_base58check_address()
        
        # Создаём транзакцию
        txn = (
            client.trx.transfer(addr, to_address, int(amount_trx * 1_000_000))
            .build()
            .sign(priv_key)
        )
        
        result = txn.broadcast()
        
        if result.get("result"):
            txid = txn.txid
            return {
                "status": "ok",
                "txid": txid,
                "amount": amount_trx,
                "explorer": f"https://tronscan.org/#/transaction/{txid}"
            }
        else:
            return {"status": "error", "message": result.get("message", "Broadcast failed")}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def send_trc20(private_key_hex: str, to_address: str, contract_address: str, amount: float, decimals: int = 6) -> dict:
    """Отправляет TRC20 токен (например USDT)"""
    try:
        priv_key = PrivateKey.fromhex(private_key_hex)
        addr = priv_key.public_key.to_base58check_address()
        
        # Контракт токена
        contract = client.get_contract(contract_address)
        
        # Вызываем transfer(address,uint256)
        amount_raw = int(amount * (10 ** decimals))
        
        txn = (
            contract.functions.transfer(to_address, amount_raw)
            .with_owner(addr)
            .fee_limit(100_000_000)
            .build()
            .sign(priv_key)
        )
        
        result = txn.broadcast()
        
        if result.get("result"):
            txid = txn.txid
            return {
                "status": "ok",
                "txid": txid,
                "amount": amount,
                "explorer": f"https://tronscan.org/#/transaction/{txid}"
            }
        else:
            return {"status": "error", "message": result.get("message", "Broadcast failed")}
    except Exception as e:
        return {"status": "error", "message": str(e)}