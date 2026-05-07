"""
==========================================================
  CekHoaks.AI - Flask API
  Endpoint: POST /analyze
  Deploy: Railway.app
==========================================================
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import re, math, json, pickle, os
import pandas as pd
from collections import Counter

app = Flask(__name__)
CORS(app)

# ══════════════════════════════════════════════
# STOPWORDS & POLA HOAKS
# ══════════════════════════════════════════════

STOPWORDS_ID = {
    "yang","dan","di","ke","dari","ini","itu","atau","dengan","untuk","pada",
    "adalah","dalam","tidak","akan","telah","juga","sudah","oleh","dapat",
    "lebih","bisa","ada","saya","anda","kita","mereka","hari","tahun","karena",
    "jika","maka","namun","tetapi","bahwa","saat","setelah","sebelum","antara",
    "sekitar","masih","hanya","sangat","kepada","tersebut","serta","para","pun",
    "lagi","bagi","seperti","atas","bawah","hingga","sejak","yakni","yaitu",
    "sehingga","agar","supaya","selain","maupun","baik","hal","cara","pihak",
    "kali","setiap","semua","salah","satu","dua","tiga","pertama","kedua",
    "jadi","lalu","kemudian","sebuah","beberapa","banyak","sedikit","paling",
    "cukup","terlalu","begitu","demikian","sama","melalui","terhadap","tentang",
    "memang","pernah","belum","sedang","menjadi","sebagai","kami","kalian",
    "kamu","dia","ia","nya","lah","terdapat","dilakukan"
}

HOAX_PATTERNS = [
    {"pattern": r"\bviral\b",                    "score": 12, "label": "viral"},
    {"pattern": r"\btersebar\b",                 "score": 10, "label": "tersebar"},
    {"pattern": r"\bberedar\b",                  "score": 10, "label": "beredar"},
    {"pattern": r"\bsegera sebarkan\b",          "score": 20, "label": "ajakan sebarkan"},
    {"pattern": r"\bsebarkan\b",                 "score": 15, "label": "sebarkan"},
    {"pattern": r"\bheboh\b",                    "score": 10, "label": "heboh"},
    {"pattern": r"\bwaspada\b",                  "score": 8,  "label": "waspada"},
    {"pattern": r"\bgeger\b|\bgempar\b",         "score": 10, "label": "geger/gempar"},
    {"pattern": r"!!+",                          "score": 10, "label": "tanda seru berlebihan"},
    {"pattern": r"\bkatanya\b",                  "score": 15, "label": "katanya"},
    {"pattern": r"\bkonon\b|\bkabarnya\b",       "score": 12, "label": "konon/kabarnya"},
    {"pattern": r"\bmicrochip\b|\bchip\b",       "score": 18, "label": "microchip/chip"},
    {"pattern": r"\bkonspirasi\b",               "score": 15, "label": "konspirasi"},
    {"pattern": r"\bgrup wa\b|\bgrup whatsapp\b","score": 12, "label": "grup WA"},
    {"pattern": r"\bselamanya\b",                "score": 8,  "label": "selamanya"},
    {"pattern": r"\bpalsu\b|\bpenipu\b",         "score": 8,  "label": "palsu/penipu"},
    {"pattern": r"\bklik link\b|\bklik tautan\b","score": 12, "label": "klik link"},
    {"pattern": r"\bselamat\b",                  "score": 12, "label": "klaim selamat menang"},
    {"pattern": r"\banda terpilih\b",            "score": 20, "label": "anda terpilih"},
    {"pattern": r"\bpemenang\b",                 "score": 15, "label": "klaim pemenang"},
    {"pattern": r"\bjuta\b",                     "score": 5,  "label": "klaim uang besar"},
    {"pattern": r"\bsebelum kedaluwarsa\b",      "score": 15, "label": "urgency kedaluwarsa"},
    {"pattern": r"\bundian berhadiah\b",         "score": 18, "label": "undian berhadiah"},
    {"pattern": r"\bbocor\b",                    "score": 8,  "label": "bocor"},
    {"pattern": r"\bdiretas\b|\bhack\b",         "score": 10, "label": "hack/diretas"},
]

# ══════════════════════════════════════════════
# NLP FUNCTIONS
# ══════════════════════════════════════════════

def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'http\S+', ' ', text)
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    tokens = [t for t in text.split() if t not in STOPWORDS_ID and len(t) > 2]
    return ' '.join(tokens)

def detect_hoax_patterns(text):
    text_lower = text.lower()
    total, found = 0, []
    for p in HOAX_PATTERNS:
        if re.search(p["pattern"], text_lower, re.IGNORECASE):
            total += p["score"]
            found.append(p["label"])
    return {"score": min(100, total), "patterns_found": found}

# ══════════════════════════════════════════════
# LOAD MODEL (diload sekali saat startup)
# ══════════════════════════════════════════════

model      = None
vectorizer = None

def load_model():
    global model, vectorizer
    model_path = os.path.join(os.path.dirname(__file__), 'model', 'nb_model.pkl')
    vec_path   = os.path.join(os.path.dirname(__file__), 'model', 'tfidf.pkl')

    if os.path.exists(model_path) and os.path.exists(vec_path):
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        with open(vec_path, 'rb') as f:
            vectorizer = pickle.load(f)
        print("[MODEL] Naive Bayes model loaded!")
    else:
        print("[MODEL] WARNING: Model file tidak ditemukan, hanya pakai pattern matching")

load_model()

# ══════════════════════════════════════════════
# KLASIFIKASI
# ══════════════════════════════════════════════

def classify(text):
    pattern_result = detect_hoax_patterns(text)
    pattern_score  = pattern_result["score"]

    nb_score = 50.0  # default jika model tidak ada
    if model and vectorizer:
        vec      = vectorizer.transform([clean_text(text)])
        prob     = model.predict_proba(vec)[0]
        nb_score = prob[1] * 100

    # Formula gabungan: 40% NB + 35% pola + 25% bonus pola ekstrem
    final = (nb_score * 0.40) + (pattern_score * 0.35)
    if pattern_score >= 70:
        final += 15  # bonus jika pola sangat kuat
    final = min(100, max(0, round(final)))

    if pattern_score >= 70 or final >= 60:
        verdict, conf = "TERINDIKASI HOAKS", "TINGGI" if final >= 75 else "SEDANG"
    elif final >= 30:
        verdict, conf = "PERLU VERIFIKASI", "SEDANG"
    else:
        verdict, conf = "KEMUNGKINAN VALID", "TINGGI" if final < 15 else "SEDANG"

    return {
        "verdict":       verdict,
        "risk_score":    final,
        "confidence":    conf,
        "nb_score":      round(nb_score, 1),
        "pattern_score": pattern_score,
        "patterns_found": pattern_result["patterns_found"]
    }

# ══════════════════════════════════════════════
# ROUTES
# ══════════════════════════════════════════════

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "service": "CekHoaks.AI API",
        "version": "1.0.0",
        "status":  "running",
        "endpoints": {
            "POST /analyze": "Analisis teks berita"
        }
    })

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    if not data or not data.get('text', '').strip():
        return jsonify({"error": "Parameter 'text' diperlukan"}), 400

    text   = data['text'].strip()
    result = classify(text)

    # Format balasan untuk WhatsApp
    emoji = "🔴" if result["verdict"] == "TERINDIKASI HOAKS" else \
            "🟡" if result["verdict"] == "PERLU VERIFIKASI" else "🟢"

    wa_reply = (
        f"{emoji} *{result['verdict']}*\n"
        f"Skor Risiko: {result['risk_score']}/100\n"
        f"Keyakinan: {result['confidence']}\n\n"
        f"📊 *Detail Analisis:*\n"
        f"• Naive Bayes: {result['nb_score']}%\n"
        f"• Pola Kata: {result['pattern_score']}/100\n"
    )

    if result["patterns_found"]:
        wa_reply += f"\n⚠️ *Pola terdeteksi:*\n"
        for p in result["patterns_found"][:5]:
            wa_reply += f"• {p}\n"

    wa_reply += "\n_CekHoaks.AI — Sistem Deteksi Hoaks_"

    return jsonify({
        "classification": result,
        "wa_reply":       wa_reply,
        "input_text":     text[:100] + "..." if len(text) > 100 else text
    })

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "model_loaded": model is not None})

# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)