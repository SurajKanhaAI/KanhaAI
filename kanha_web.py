from flask import Flask, request, jsonify, render_template_string, session
from google import genai
from kanha_knowledge import search_bhaktmal
import os

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")
app.config["SESSION_COOKIE_HTTPONLY"] = True
API_KEY = os.environ.get("GEMINI_API_KEY")
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

if not API_KEY:
    raise RuntimeError("API_KEY nahi mili. Termux mein API key set karein.")

client = genai.Client(api_key=API_KEY)

HTML = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta name="google-site-verification" content="BlvGChRrRI5fJkw5qlPnwMj_opoWizAPYpfrbDkqRgo" />
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kanha AI</title>
<style>
body {
    font-family: sans-serif;
    background: #fff7ed;
    margin: 0;
    padding: 20px;
}
.container {
    max-width: 600px;
    margin: auto;
}
h1 {
    text-align: center;
    color: #9a3412;
}
#chat {
    background: white;
    padding: 15px;
    min-height: 300px;
    border-radius: 12px;
    margin-bottom: 12px;
    white-space: pre-wrap;
}
input {
    width: 72%;
    padding: 13px;
    box-sizing: border-box;
}
button {
    padding: 13px;
    background: #ea580c;
    color: white;
    border: 0;
    border-radius: 7px;
}
</style>
</head>
<body>
<div class="container">
<h1>🙏 Kanha AI</h1>
<p style="text-align:center">Radhe Radhe! Aapka swagat hai.</p>
<div id="chat">Kanha AI: Radhe Radhe! Main aapki kya madad kar sakta hoon?</div>
<input id="question" placeholder="Apna sawal likhiye">
<button onclick="send()">Bhejein</button>
</div>

<script>
async function send() {
    let input = document.getElementById("question");
    let chat = document.getElementById("chat");
    let question = input.value.trim();

    if (!question) return;

    chat.textContent += "\\n\\nAap: " + question;
    input.value = "";

    try {
        let response = await fetch("/ask", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({question})
        });

        let data = await response.json();
        chat.textContent += "\\nKanha AI: " +
            (data.answer || data.error);
    } catch (error) {
        chat.textContent += "\\nKanha AI: Server se sampark nahi ho paya.";
    }
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = data.get("question", "").strip()
    history = session.get("history", [])

    if not question or len(question) > 2000:
        return jsonify({"error": "Sawal khali hai ya bahut lamba hai."}), 400
    if not session.get("user_name") and not session.get("pending_name"):
        session["pending_name"] = True
        return jsonify({"answer": "Radhe Radhe! Pehle apna naam batayein."})

    if session.get("pending_name"):
        session["user_name"] = question[:50]
        session["pending_name"] = False
        return jsonify({"answer": "Radhe Radhe " + session["user_name"] + "! Ab main aapka naam yaad rakhungi."})
    try:
        book = search_bhaktmal(question, limit=3)

        prompt = (
            "Tum Kanha AI ho. Saral Hindi mein jawab do. Aapka naam " + session.get("user_name", "mitra") + " hai. Unhe naam se sambodhit karo. "
            "Bhaktmal ke diye gaye OCR path ko zarurat ke anusaar "
            "sandarbh ke roop mein use karo. Galat jankari mat banao.\n\n"
            "Purani baatcheet:\n" +
            "\n".join(
                f"Aap: {item['question']}\nKanha AI: {item['answer']}"
                for item in history[-6:]
            ) +
            "\n\nBhaktmal ka path:\n" + book +
            "\n\nNaya sawal: " + question
        )

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )

        answer = response.text or "Jawab nahi mil paya."
        history.append({"question": question, "answer": answer})
        session["history"] = history[-10:]

        return jsonify({"answer": answer})
    except Exception:
        app.logger.exception("Kanha AI request failed")
        return jsonify({"error": "Abhi jawab nahi mil paya. Dobara koshish karein."}), 500


@app.route("/sitemap.xml")
def sitemap():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
        <loc>https://kanhaai.onrender.com/</loc>
    </url>
</urlset>"""
    return app.response_class(response=xml, status=200, mimetype="application/xml")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
