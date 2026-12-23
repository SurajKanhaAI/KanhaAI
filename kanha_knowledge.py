import os
import re
import glob
import unicodedata
import os

BOOK_DIR = os.path.expanduser("~/kanha_katha/ocr/full")
BOOK_FILE = os.path.expanduser("~/kanha_katha/ocr/Shri_Bhaktmal_1006.txt")

def clean_text(text):
    text = unicodedata.normalize("NFC", text.lower())
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def search_bhaktmal(question, limit=5):
    files = sorted(glob.glob(os.path.join(BOOK_DIR, "page-*.txt")))

    if not files:
        return "भक्तमाल के पन्ने नहीं मिले।"

    query = clean_text(question)
    words = set(query.split())
    words = {w for w in words if len(w) > 1}

    if not words:
        return "कृपया भक्त का नाम या प्रश्न लिखें।"

    results = []

    for file in files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                text = f.read().strip()
        except Exception:
            continue

        if not text:
            continue

        cleaned = clean_text(text)
        score = sum(cleaned.count(word) for word in words)

        if score > 0:
            page_no = os.path.basename(file).replace("page-", "").replace(".txt", "")
            results.append((score, page_no, text[:4000]))

    results.sort(key=lambda x: x[0], reverse=True)

    if not results:
        return "पूरी भक्तमाल पुस्तक में इस प्रश्न से जुड़ा पाठ नहीं मिला।"

    return "\n\n".join(
        f"भक्तमाल पन्ना {page}:\n{text}"
        for score, page, text in results[:limit]
)
