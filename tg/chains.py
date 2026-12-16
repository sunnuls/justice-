# chains.py — деривация адресов по всем цепочкам из одного сида
from bip_utils import Bip39SeedGenerator, Bip44, Bip44Coins, Bip44Changes, Bip84, Bip84Coins

def _seed(mnemonic: str):
    return Bip39SeedGenerator(mnemonic).Generate()

def derive_all(mnemonic: str) -> list:
    s = _seed(mnemonic)
    out = []

    # EVM / Ethereum
    try:
        e = (Bip44.FromSeed(s, Bip44Coins.ETHEREUM)
             .Purpose().Coin().Account(0)
             .Change(Bip44Changes.CHAIN_EXT).AddressIndex(0))
        out.append({
            "chain": "EVM", "path": "m/44'/60'/0'/0/0",
            "address": e.PublicKey().ToAddress(),
            "priv": "0x" + e.PrivateKey().Raw().ToHex(),
        })
    except Exception as ex:
        print(f"[!] EVM derive: {ex}")

    # Bitcoin legacy (BIP44, 1...)
    try:
        b = (Bip44.FromSeed(s, Bip44Coins.BITCOIN)
             .Purpose().Coin().Account(0)
             .Change(Bip44Changes.CHAIN_EXT).AddressIndex(0))
        out.append({
            "chain": "BTC", "path": "m/44'/0'/0'/0/0",
            "address": b.PublicKey().ToAddress(),
            "priv": b.PrivateKey().Raw().ToHex(),
        })
    except Exception as ex:
        print(f"[!] BTC legacy derive: {ex}")

    # Bitcoin native segwit (BIP84, bc1...)
    try:
        b = (Bip84.FromSeed(s, Bip84Coins.BITCOIN)
             .Purpose().Coin().Account(0)
             .Change(Bip44Changes.CHAIN_EXT).AddressIndex(0))
        out.append({
            "chain": "BTC", "path": "m/84'/0'/0'/0/0",
            "address": b.PublicKey().ToAddress(),
            "priv": b.PrivateKey().Raw().ToHex(),
        })
    except Exception as ex:
        print(f"[!] BTC segwit derive: {ex}")

    # Tron
    try:
        t = (Bip44.FromSeed(s, Bip44Coins.TRON)
             .Purpose().Coin().Account(0)
             .Change(Bip44Changes.CHAIN_EXT).AddressIndex(0))
        out.append({
            "chain": "TRON", "path": "m/44'/195'/0'/0/0",
            "address": t.PublicKey().ToAddress(),
            "priv": t.PrivateKey().Raw().ToHex(),
        })
    except Exception as ex:
        print(f"[!] TRON derive: {ex}")

    # Выводим все адреса для дебага
    print("\n=== Деривированные адреса ===")
    for e in out:
        print(f"[DERIVE] {e['chain']}: {e['address']}")
    print("=============================\n")

    return out