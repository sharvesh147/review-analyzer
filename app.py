import csv, io, os, re
from collections import Counter
import psycopg
from psycopg.rows import dict_row
from flask import Flask, jsonify, request
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
vader = SentimentIntensityAnalyzer()

# Feature name -> words that mention it. Add words for your product type.
FEATURES = {
    "Battery": "battery charge charging backup", "Camera": "camera photo photos video",
    "Display": "display screen brightness", "Sound": "sound audio speaker bass mic",
    "Performance": "performance speed fast slow lag hang", "Build quality": "build quality material sturdy durable broke broken",
    "Design": "design look looks style colour color", "Price": "price cost value money expensive cheap",
    "Delivery": "delivery shipping packaging package arrived", "Service": "service support warranty refund replacement",
    "Comfort": "comfort comfortable fit size", "Ease of use": "easy setup install difficult interface",
}
FEATURES = {k: set(v.split()) for k, v in FEATURES.items()}
STOP = set("""a an the and or but if is it its it's this that these those i me my we our you your he she they them
was were are be been am to of in on for with at by from as so very too just not no have has had do does did will would
can could should than then there here also one all any some more most after before when which who what how only really
product item bought buy get got use used using day days week weeks month months""".split())

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/reviews_db")

def db():
    # Leaving a "with db()" block commits (or rolls back on error) and closes the connection
    return psycopg.connect(DATABASE_URL)

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS reviews(
            id SERIAL PRIMARY KEY, product TEXT NOT NULL, text TEXT NOT NULL,
            score REAL NOT NULL, label TEXT NOT NULL)""")

def score(text):
    s = vader.polarity_scores(text)["compound"]
    return s, "positive" if s >= 0.05 else "negative" if s <= -0.05 else "neutral"

def parse(raw, is_csv):
    if not is_csv:
        return [line.strip() for line in raw.splitlines() if line.strip()]
    rows = list(csv.reader(io.StringIO(raw.lstrip("\ufeff"))))
    if not rows:
        return []
    head = [h.strip().lower() for h in rows[0]]
    col = next((i for i, h in enumerate(head) if h in ("review", "reviews", "review_text", "text", "comment")), None)
    if col is None:
        raise ValueError("The CSV needs a column named 'review'.")
    return [r[col].strip() for r in rows[1:] if len(r) > col and r[col].strip()]

def analyze(rows):
    dist = Counter(r["label"] for r in rows)
    features, words = {}, {"positive": Counter(), "negative": Counter()}
    for r in rows:
        seen = set()
        # Split into clauses so "great camera but poor battery" counts both ways
        for clause in re.split(r"[.!?;,]|\bbut\b|\bhowever\b", r["text"].lower()):
            tokens = re.findall(r"[a-z']+", clause)
            label = score(clause)[1]
            if label == "neutral":
                continue
            words[label].update(t for t in tokens if t not in STOP and len(t) > 2)
            for name, keys in FEATURES.items():
                if keys & set(tokens) and (name, label) not in seen:
                    seen.add((name, label))
                    features.setdefault(name, {"positive": 0, "negative": 0})[label] += 1
    return dist, features, words

def summarize(dist, features):
    total = sum(dist.values())
    pos, neg = dist["positive"] / total, dist["negative"] / total
    mood = "mostly positive" if pos >= 0.6 else "mostly negative" if neg >= 0.6 else "mixed"
    text = f"Opinion is {mood}: {pos:.0%} of {total} reviews are positive and {neg:.0%} are negative."
    for label, lead in (("positive", "Customers praise"), ("negative", "Common complaints concern")):
        top = sorted((f for f in features if features[f][label]), key=lambda f: -features[f][label])[:3]
        if top:
            text += f" {lead} {', '.join(top).lower()}."
    if total < 10:
        text += " There are few reviews, so treat this as an early signal."
    return text

@app.get("/")
def home():
    return app.send_static_file("index.html")

@app.get("/api/products")
def products():
    with db() as con:
        return jsonify([r[0] for r in con.execute("SELECT DISTINCT product FROM reviews ORDER BY product")])

@app.post("/api/analyze")
def upload():
    data = request.get_json(silent=True) or {}
    product = str(data.get("product", "")).strip()
    try:
        texts = parse(str(data.get("text", "")), bool(data.get("csv")))
    except (ValueError, csv.Error) as e:
        return jsonify(error=str(e)), 400
    if not product or not texts:
        return jsonify(error="Enter a product name and at least one review."), 400
    with db() as con:
        con.cursor().executemany("INSERT INTO reviews(product,text,score,label) VALUES(%s,%s,%s,%s)",
                        [(product, t, *score(t)) for t in texts])
    return jsonify(product=product)

@app.get("/api/dashboard")
def dashboard():
    with db() as con:
        rows = con.cursor(row_factory=dict_row).execute(
            "SELECT text,score,label FROM reviews WHERE product=%s ORDER BY id",
            (request.args.get("product", ""),)).fetchall()
    if not rows:
        return jsonify(error="No reviews stored for this product."), 404
    dist, features, words = analyze(rows)
    return jsonify(distribution=dist, features=features, summary=summarize(dist, features), reviews=rows,
                   words={k: v.most_common(30) for k, v in words.items()})

if __name__ == "__main__":
    init_db()
    app.run(port=8000)
