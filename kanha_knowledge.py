
import os
import glob

BOOK_DIR = os.path.expanduser("~/kanha_katha/ocr/full")

def search_bhaktmal(question, limit=3):
    files = sorted(glob.glob(os.path.join(BOOK_DIR, "page-*.txt")))

    if not files:
        return "भक्तमाल के पन्ने नहीं मिले।"

    words = set(question.lower().split())
    results = []

    for file in files:
        with open(file, "r", encoding="utf-8") as f:
            text = f.read().strip()

        score = sum(1 for word in words if word in text.lower())

        if score:
            page_no = os.path.basename(file).replace("page-", "").replace(".txt", "")
            results.append((score, page_no, text[:1500]))

    results.sort(reverse=True)

    if not results:
        return "भक्तमाल में इस सवाल से जुड़ा पाठ नहीं मिला।"

    return "\n\n".join(
        f"भक्तमाल पन्ना {page}:\n{text}"
        for score, page, text in results[:limit]
    )

