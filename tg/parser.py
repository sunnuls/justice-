# parser.py — BIP39 seed parser
from mnemonic import Mnemonic
import re

mnemo = Mnemonic("english")
BIP39_WORDS = set(mnemo.wordlist)

def find_seed_phrases(text: str) -> list:
    """Ищет в тексте последовательности 12/24 слов из BIP39 wordlist."""
    tokens = re.findall(r'[a-zA-Z]+', text.lower())
    results = []
    
    i = 0
    while i < len(tokens):
        # Пробуем 24 слова
        if i + 24 <= len(tokens):
            chunk = tokens[i:i+24]
            if all(w in BIP39_WORDS for w in chunk):
                phrase = " ".join(chunk)
                valid = mnemo.check(phrase)
                results.append({
                    "words": chunk,
                    "count": 24,
                    "valid": valid,
                    "phrase": phrase
                })
                i += 24
                continue
        
        # Пробуем 12 слов
        if i + 12 <= len(tokens):
            chunk = tokens[i:i+12]
            if all(w in BIP39_WORDS for w in chunk):
                phrase = " ".join(chunk)
                valid = mnemo.check(phrase)
                results.append({
                    "words": chunk,
                    "count": 12,
                    "valid": valid,
                    "phrase": phrase
                })
                i += 12
                continue
        
        i += 1
    
    return results

def format_seed(seed: dict, index: int = 1) -> str:
    """Красивое форматирование сид-фразы."""
    words = seed["words"]
    count = seed["count"]
    valid = seed["valid"]
    
    cols = 3
    rows = (count + cols - 1) // cols
    
    lines = []
    lines.append(f"🔑 <b>Seed #{index}</b>")
    lines.append("━" * 30)
    
    for r in range(rows):
        row_words = []
        for c in range(cols):
            idx = r + c * rows
            if idx < count:
                row_words.append(f"{idx+1:2d}. {words[idx]:<10}")
        lines.append("  ".join(row_words))
    
    lines.append("━" * 30)
    
    status = "✅ <b>Valid BIP39</b>" if valid else "⚠️ <b>Invalid checksum</b>"
    lines.append(f"{status} ({count} words)")
    
    return "\n".join(lines)

def parse_file_content(content: str, filename: str) -> list:
    """Парсит файл (txt/csv/json как текст) и возвращает список сидов."""
    return find_seed_phrases(content) 