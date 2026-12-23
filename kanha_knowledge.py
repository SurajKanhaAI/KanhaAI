import re
import unicodedata
import os

BOOK_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "knowledge",
    "bhaktmal",
    "Shri_Bhaktmal_1006.txt"
)

def clean_text(text):
    text = unicodedata.normalize("NFC", text.lower())
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def search_bhaktmal(question, limit=5):
    if not os.path.exists(BOOK_FILE):
        return "भक्तमाल की पुस्तक नहीं मिली।"

    with open(BOOK_FILE, "r", encoding="utf-8") as f:
        book = f.read()

    question = question.lower()

    aliases = {
        "hari das": "हरिदास",
        "haridas": "हरिदास",
        "swami haridas": "हरिदास",
        "hari das ji": "हरिदास"
    }

    for old, new in aliases.items():
        question = question.replace(old, new)

    words = set(clean_text(question).split())
    words = {w for w in words if len(w) > 1}

    if not words:
        return "कृपया भक्त का नाम या प्रश्न लिखें।"

    pages = re.split(
        r"========== page-(\d+) ==========",
        book
    )

    results = []

    for i in range(1, len(pages), 2):
        page_no = pages[i]
        text = pages[i + 1].strip()

        if not text:
            continue

        cleaned = clean_text(text)
        score = sum(cleaned.count(word) for word in words)

        # श्रीहरिदासजी रसिक की सही कथा को प्राथमिकता
        if page_no in {"0620", "0621", "0622"}:
             score += 1000

        if score > 0:
            results.append((score, page_no, text[:4000]))

    results.sort(key=lambda x: x[0], reverse=True)

    if not results:
        return "भक्तमाल में इस प्रश्न से जुड़ा पाठ नहीं मिला।"

    return "\n\n".join(
        f"भक्तमाल पन्ना {page}:\n{text}"
        for score, page, text in results[:limit])
