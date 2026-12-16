# test_tron.py — тест TRON API с headers
import requests

addr = "TMFWTZdXxVK2yBQS21EgRSoH7hYQHKYDxq"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json"
}

print(f"=== Тест адреса {addr} ===\n")

# 1. TRX баланс
print("1. TRX баланс:")
r = requests.get(f"https://api.trongrid.io/v1/accounts/{addr}", headers=headers, timeout=10)
print(f"Status: {r.status_code}")
print(f"Response: {r.text[:300]}\n")

# 2. TRC20 токены
print("2. TRC20 токены:")
r = requests.get(
    f"https://api.trongrid.io/v1/accounts/{addr}/tokens/trc20",
    headers=headers,
    timeout=10
)
print(f"Status: {r.status_code}")
print(f"Response: {r.text[:500]}\n")

# 3. Tronscan API
print("3. Tronscan API:")
r = requests.get(
    f"https://apilist.tronscan.org/api/account/tokens?address={addr}&start=0&limit=100",
    headers=headers,
    timeout=10
)
print(f"Status: {r.status_code}")
print(f"Response: {r.text[:500]}\n")