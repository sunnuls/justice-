# verify_addrs.py — проверка чексумм адресов BTC / ETH / TRON
import hashlib
import base58

CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

def _polymod(values):
    GEN = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    chk = 1
    for v in values:
        b = chk >> 25
        chk = ((chk & 0x1ffffff) << 5) ^ v
        for i in range(5):
            chk ^= GEN[i] if ((b >> i) & 1) else 0
    return chk

def _hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]

def btc_valid(addr: str) -> bool:
    a = addr.lower()
    hrp, _, data = a.rpartition('1')
    if hrp != 'bc':
        return False
    dec = [CHARSET.find(c) for c in data]
    if any(d < 0 for d in dec):
        return False
    return _polymod(_hrp_expand(hrp) + dec) == 1

def eth_valid(addr: str) -> bool:
    try:
        from web3 import Web3
        return Web3.is_checksum_address(addr)
    except Exception:
        return False

def tron_valid(addr: str) -> bool:
    try:
        raw = base58.b58decode(addr)
        payload, cs = raw[:-4], raw[-4:]
        h = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
        return h == cs
    except Exception:
        return False

ADDRS = {
    "BTC":  "bc1q2jqatc3evtyn7gqzw5fnthngf4lq3s9c9y6s5p",
    "ETH":  "0xeebcdc1523B84B64Fa7Fa19439f4131f156A48Bf",
    "TRON": "TKck4RZJ9wfY8Mrtb834pzxRosxihpEJqQ",
}

print("=== Проверка адресов ===")
print(f"BTC  : {'✅ VALID' if btc_valid(ADDRS['BTC'])  else '❌ INVALID'}  {ADDRS['BTC']}")
print(f"ETH  : {'✅ VALID' if eth_valid(ADDRS['ETH'])  else '❌ INVALID'}  {ADDRS['ETH']}")
print(f"TRON : {'✅ VALID' if tron_valid(ADDRS['TRON']) else '❌ INVALID'}  {ADDRS['TRON']}")