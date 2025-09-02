import os
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import mysql.connector
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
HF_API_KEY = os.getenv("HF_API_KEY")
HF_MODEL = "distilbert-base-uncased-finetuned-sst-2-english"
HF_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL}"
HEADERS = {"Authorization": f"Bearer {HF_API_KEY}"}

app = Flask(__name__)
CORS(app)

# MySQL connection
db = mysql.connector.connect(
    host=os.getenv("DB_HOST", "localhost"),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    database=os.getenv("DB_NAME", "emotion_tracker")
)
cursor = db.cursor(dictionary=True)

# Home page
@app.route("/")
def index():
    return render_template("index.html")
@app.route("/history_page")
def history_page():
    cursor.execute("SELECT text, emotion, confidence, created_at FROM entries ORDER BY created_at ASC")
    rows = cursor.fetchall()
    return render_template("history.html", entries=rows)


# Analyze text
@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()

    if not text:
        return jsonify({
            "text": "",
            "dominant": "unknown",
            "confidence": 0.0,
            "scores": [],
            "error": "No text provided"
        })

    scores = []
    emotion, confidence = "unknown", 0.0

    try:
        response = requests.post(HF_URL, headers=HEADERS, json={"inputs": text})
        result = response.json()
        print("Hugging Face response:", result)

        if isinstance(result, list) and len(result) > 0:
            scores = result[0]
            best = max(scores, key=lambda x: x.get('score', 0))
            emotion = best.get('label', "unknown")
            confidence = float(round(best.get('score', 0) * 100, 2))
        else:
            if isinstance(result, dict) and "error" in result:
                print("Hugging Face API Error:", result["error"])

    except Exception as e:
        print("Error calling Hugging Face API:", e)

    # Save to MySQL
    try:
        cursor.execute(
            "INSERT INTO entries (text, emotion, confidence) VALUES (%s, %s, %s)",
            (text, emotion, confidence)
        )
        db.commit()
    except Exception as db_error:
        print("Database error:", db_error)

    return jsonify({
        "text": text,
        "dominant": emotion,
        "confidence": confidence,
        "scores": scores
    })

# Fetch history
@app.route("/history", methods=["GET"])
def history():
    cursor.execute("SELECT text, emotion, confidence, created_at FROM entries ORDER BY created_at ASC")
    rows = cursor.fetchall()
    return jsonify(rows)

if __name__ == "__main__":
    app.run(debug=True)
