from flask import Flask, request, jsonify, render_template_string, session
from google import genai
from kanha_knowledge import search_bhaktmal
from flask import Flask, request, jsonify, render_template_string, session
from google import genai
from kanha_knowledge import search_bhaktmal
from supabase import create_client
import os
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_PUBLISHABLE_KEY")

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")
app.config["SESSION_COOKIE_HTTPONLY"] = True
API_KEY = os.environ.get("GEMINI_API_KEY")
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

if not API_KEY:
    raise RuntimeError("API_KEY nahi mili. Termux mein API key set karein.")

client = genai.Client(api_key=API_KEY)
if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Supabase ki settings nahi mili.")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
def get_logged_in_user():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1]

    try:
        result = supabase.auth.get_user(token)
        return result.user
    except Exception:
        app.logger.warning("Login token verification failed")
        return None
HTML = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta name="google-site-verification" content="BlvGChRrRI5fJkw5qlPnwMj_opoWizAPYpfrbDkqRgo" />
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kanha AI</title>
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>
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

.poster {
    display: block;
    width: 100%;
    max-width: 420px;
    height: auto;
    margin: 0 auto 18px;
    border-radius: 14px;
}
</style>
</head>
<body>
<div class="container">
<img src="/static/kanha_poster.png" class="poster" alt="Kanha AI Radha Krishna poster">\n<h1>🙏 Kanha AI</h1>
<p style="text-align:center">Radhe Radhe! Aapka swagat hai.</p>
<div id="auth">
    <h2>🙏 Kanha AI Login</h2>

    <input id="name" placeholder="Apna naam">
    <input id="email" type="email" placeholder="Email">
    <input id="password" type="password" placeholder="Password (8+ characters)">

    <button onclick="signup()">Naya Account Banayein</button>
    <button onclick="login()">Login Karein</button>
    <button onclick="logout()">Logout</button>

    <p id="authMessage"></p>
</div>

<div id="chat">Kanha AI: Radhe Radhe! Main aapki kya madad kar sakta hoon?</div>
<input id="question" placeholder="Apna sawal likhiye">
<button onclick="send()">Bhejein</button>
</div>
<script>

const SUPABASE_URL = {{ supabase_url|tojson }};
const SUPABASE_KEY = {{ supabase_key|tojson }};

const sb = window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY);
let currentSession = null;

async function signup() {
    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    if (!name || !email || password.length < 8) {
        document.getElementById("authMessage").textContent =
            "Naam, email aur 8+ character password bharein.";
        return;
    }

    const {data, error} = await sb.auth.signUp({
        email,
        password,
        options: {data: {user_name: name}}
    });

    if (error) {
        document.getElementById("authMessage").textContent = error.message;
        return;
    }

    if (!data.session) {
        document.getElementById("authMessage").textContent =
            "Email check karein aur confirmation ke baad Login karein.";
        return;
    }

    await afterLogin(data.session, name);
}

async function login() {
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    const {data, error} = await sb.auth.signInWithPassword({
        email, password
    });

    if (error) {
        document.getElementById("authMessage").textContent = error.message;
        return;
    }

    await afterLogin(data.session);
}

async function afterLogin(session, name = "") {
    currentSession = session;

    const response = await fetch("/profile", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + session.access_token
        },
        body: JSON.stringify({
            user_name: name || session.user.user_metadata.user_name || "Mitra"
        })
    });

    const result = await response.json();

    if (!response.ok) {
        document.getElementById("authMessage").textContent =
            result.error || "Profile save nahi hui.";
        return;
    }

    document.getElementById("authMessage").textContent = "Login safal! Radhe Radhe!";
    document.getElementById("auth").style.display = "none";
    document.getElementById("chat").style.display = "block";
    document.getElementById("question").style.display = "block";
}

async function logout() {
    await sb.auth.signOut();
    currentSession = null;
    document.getElementById("auth").style.display = "block";
    document.getElementById("chat").style.display = "none";
    document.getElementById("question").style.display = "none";
}

async function send() {
    if (!currentSession) {
        alert("Pehle Login karein.");
        return;
    }

    const input = document.getElementById("question");
    const chat = document.getElementById("chat");
    const question = input.value.trim();

    if (!question) return;

    chat.textContent += "\\n\\nAap: " + question;
    input.value = "";

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + currentSession.access_token
            },
            body: JSON.stringify({question})
        });

        const data = await response.json();
        chat.textContent += "\\nKanha AI: " + (data.answer || data.error);
    } catch (error) {
        chat.textContent += "\\nKanha AI: Server se sampark nahi ho paya.";
    }
}

sb.auth.onAuthStateChange((event, session) => {
    if (session) {
        currentSession = session;
        document.getElementById("auth").style.display = "none";
        document.getElementById("chat").style.display = "block";
        document.getElementById("question").style.display = "block";
    }
});
</script>
</body>
</html>
"""
@app.route("/profile", methods=["POST"])
def save_profile():
    user = get_logged_in_user()

    if not user:
        return jsonify({"error": "Pehle Login karein."}), 401

    data = request.get_json(silent=True) or {}
    user_name = str(data.get("user_name", "")).strip()[:50]

    if not user_name:
        return jsonify({"error": "Apna naam likhein."}), 400

    try:
        db = create_client(SUPABASE_URL, SUPABASE_KEY)
        db.postgrest.auth(request.headers["Authorization"].split(" ", 1)[1])

        existing = db.table("kanha_users").select("id").eq("id", str(user.id)).execute()

        if not existing.data:
            db.table("kanha_users").insert({
                "id": str(user.id),
                "user_name": user_name
            }).execute()

        return jsonify({"message": "Profile save ho gayi."})

    except Exception:
        app.logger.exception("Profile save failed")
        return jsonify({"error": "Profile save nahi ho payi."}), 500
@app.route("/")
def home():
    return render_template_string(
    HTML,
    supabase_url=SUPABASE_URL,
    supabase_key=SUPABASE_KEY
)
@app.route("/ask", methods=["POST"])
def ask():
    user = get_logged_in_user()

    if not user:
        return jsonify({"error": "Pehle Login karein."}), 401

    token = request.headers.get("Authorization", "").split(" ", 1)[1]

    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()

    if not question or len(question) > 2000:
        return jsonify({"error": "Sawal khali hai ya bahut lamba hai."}), 400

    try:
        db = create_client(SUPABASE_URL, SUPABASE_KEY)
        db.postgrest.auth(token)

        profile = (
            db.table("kanha_users")
            .select("user_name")
            .eq("id", str(user.id))
            .limit(1)
            .execute()
        )

        user_name = "mitra"
        if profile.data:
            user_name = profile.data[0]["user_name"]

        old_chats = (
            db.table("kanha_chats")
            .select("question,answer")
            .eq("user_id", str(user.id))
            .order("id", desc=False)
            .limit(6)
            .execute()
        )

        history_text = "\n".join(
            f"Aap: {item['question']}\nKanha AI: {item['answer']}"
            for item in old_chats.data
        )

        book = search_bhaktmal(question, limit=3)

        prompt = (
            "Tum Kanha AI ho. Saral Hindi mein jawab do. "
            "Is user ka naam " + user_name + " hai. " "User se dobara naam kabhi mat puchhna. " "Seedhe sawal ka jawab do aur zarurat par user ko naam se sambodhit karo. "
            "sandarbh ke roop mein use karo. Galat jankari mat banao.\n\n""Bhaktmal ke diye gaye path ko apna mukhya aadhar banao. "
"Jab path mein uttar maujood ho, usi ke aadhar par saral Hindi mein jawab do. "
"Path ko nazarandaz mat karo aur yah mat kaho ki path maujood nahi hai. "
"Path mein jankari na ho tabhi saaf batao. "
"Apni taraf se katha mat banao.\n\n"
            "Purani baatcheet:\n" + history_text +
            "\n\nBhaktmal ka path:\n" + book +
            "\n\nNaya sawal: " + question
        )

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )

        answer = response.text or "Jawab nahi mil paya."

        db.table("kanha_chats").insert({
            "user_id": str(user.id),
            "question": question,
            "answer": answer
        }).execute()

        return jsonify({"answer": answer})

    except Exception:
        app.logger.exception("Kanha AI request failed")
        return jsonify({
            "error": "Abhi jawab nahi mil paya. Dobara koshish karein."
        }), 500
@app.route("/sitemap.xml")
def sitemap():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
        <loc>https://kanhaai.onrender.com/</loc>
    </url>
</urlset>"""
    return app.response_class(
        response=xml,
        status=200,
        mimetype="application/xml"
    )
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
