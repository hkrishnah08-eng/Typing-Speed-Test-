from flask import Flask, render_template, jsonify, request
import random, time, math

app = Flask(__name__)

# ── Sentences ──────────────────────────────────────────────────────────────────
SENTENCES = {
    "Easy": [
        "The cat sat on the mat.",
        "I like to eat cake and pie.",
        "The sun is bright and warm today.",
        "She runs fast every single morning.",
        "Dogs are loyal and friendly pets.",
        "The boy played in the green park.",
        "We went to the store for milk.",
        "He reads a book every night.",
        "The sky is blue and clear.",
        "Birds fly high above the trees.",
        "My dog loves to play in the yard.",
        "She sang a song by the window.",
        "The baby smiled at the bright light.",
        "We ate lunch under the big oak tree.",
        "Tom helped his mom wash the car.",
    ],
    "Medium": [
        "The quick brown fox jumps over the lazy dog.",
        "Python is a versatile language used in web development and data science.",
        "Consistency is the key to mastering any skill you want to develop.",
        "Practice does not make perfect, only perfect practice makes perfect.",
        "The journey of a thousand miles begins with a single step forward.",
        "Every great developer got there by solving problems they were unqualified to solve.",
        "Success is not final and failure is not fatal; it is the courage to continue.",
        "Reading books regularly expands your vocabulary and improves your thinking.",
        "A good programmer writes code that humans can understand, not just machines.",
        "Technology is best when it brings people together and solves real problems.",
        "Discipline is the bridge between your goals and your actual accomplishments.",
        "Every morning is a chance to reset your mindset and start fresh again.",
    ],
    "Hard": [
        "Cryptographic algorithms such as RSA and AES ensure data integrity and confidentiality.",
        "The polymorphic behavior of object-oriented systems enables extensibility and abstraction.",
        "Asynchronous programming paradigms leverage event loops to achieve non-blocking I/O operations.",
        "Photosynthesis converts carbon dioxide and water into glucose using light energy from the sun.",
        "The Byzantine Generals Problem illustrates the challenge of achieving consensus in distributed systems.",
        "Quantum entanglement defies classical intuitions, demonstrating instantaneous correlation across distances.",
        "Machine learning models require hyperparameter tuning, regularization, and cross-validation to generalize.",
        "Epidemiological studies distinguish correlation from causation using controlled experimental methodologies.",
        "The Fourier transform decomposes a function of time into its constituent frequency components.",
        "Convolutional neural networks exploit spatial hierarchies to extract features from high-dimensional image data.",
    ],
    "Paragraph": [
        "The sun rose slowly over the quiet hills, painting the sky in shades of orange and gold. Birds began to sing in the trees, welcoming a new day with cheerful melodies. A gentle breeze swept through the meadow, carrying the sweet scent of wildflowers. Children laughed as they ran across the dewy grass, chasing butterflies in the warm morning light. It was the kind of morning that made you glad to be alive.",
        "Programming is both an art and a science that rewards patience and precision. A single misplaced semicolon can bring an entire application to a grinding halt. Yet experienced developers learn to embrace bugs as puzzles rather than failures. Each error is a clue that leads you closer to a deeper understanding of the system. Over time, the discipline of careful thinking becomes second nature to every skilled coder.",
        "The human brain is capable of remarkable feats of memory, creativity, and abstract reasoning. Neuroscientists have discovered that the brain remains plastic throughout life, forming new connections in response to experience. Learning a new language, playing a musical instrument, or solving complex puzzles all stimulate neural growth. Sleep plays a critical role in consolidating memories and flushing out metabolic waste from brain tissue. Taking care of your mind is just as important as taking care of your body.",
        "Artificial intelligence is rapidly reshaping industries from healthcare and finance to transportation and entertainment. Large language models can now generate coherent text, translate languages, and write functional code with surprising fluency. However, concerns about bias, misinformation, and job displacement continue to fuel important ethical debates. Researchers are working on techniques to make AI systems more transparent, fair, and aligned with human values. The decisions we make today about AI governance will shape society for decades to come.",
    ],
}

GRADE_MESSAGES = {
    "A+": ["🏆 PERFECT SCORE! You're a typing legend!", "🌟 Flawless! Nothing can stop you!", "🚀 Outstanding! You've mastered the keyboard!"],
    "A":  ["🎉 Excellent work! Almost flawless!", "⭐ Amazing performance! Keep it up!", "🔥 On fire! Superb accuracy and speed!"],
    "B":  ["👏 Great job! You're getting really good!", "💪 Solid performance! Push for an A next time!", "😊 Well done! You're above average!"],
    "C":  ["👍 Good effort! Practice makes perfect!", "📈 You're improving! Keep going!", "🙂 Not bad! A little more focus and you'll nail it!"],
    "D":  ["💡 Keep practising — you'll get there!", "🛠 Focus on accuracy first, speed will follow!", "📝 Every expert was once a beginner. Keep typing!"],
    "F":  ["💪 Don't give up! Every attempt makes you better!", "🔄 Try again — you've got this!", "🌱 Rome wasn't built in a day. Keep practising!"],
}

def calc_grade(wpm, accuracy):
    wpm_score = min(wpm / 100, 1.0) * 100
    combined  = accuracy * 0.60 + wpm_score * 0.40
    marks     = round(combined)
    if marks >= 90:   grade = "A+"
    elif marks >= 80: grade = "A"
    elif marks >= 70: grade = "B"
    elif marks >= 60: grade = "C"
    elif marks >= 50: grade = "D"
    else:             grade = "F"
    return grade, marks

def get_char_errors(typed, target):
    errors = []
    max_len = max(len(typed), len(target))
    for i in range(max_len):
        if i >= len(typed):
            errors.append({"pos": i+1, "got": "—", "expected": target[i], "kind": "missing"})
        elif i >= len(target):
            errors.append({"pos": i+1, "got": typed[i], "expected": "—", "kind": "extra"})
        elif typed[i] != target[i]:
            errors.append({"pos": i+1, "got": typed[i], "expected": target[i], "kind": "wrong"})
    return errors

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/sentence")
def get_sentence():
    level = request.args.get("level", "Medium")
    pool = SENTENCES.get(level, SENTENCES["Medium"])
    sentence = random.choice(pool)
    return jsonify({"sentence": sentence, "level": level})

@app.route("/api/result", methods=["POST"])
def calculate_result():
    data = request.json
    word_log  = data.get("word_log", [])
    elapsed   = max(data.get("elapsed", 0.1), 0.1)
    total     = len(word_log)
    word_errs = sum(1 for w in word_log if not w["correct"])
    char_errs = sum(w.get("n_char_err", 0) for w in word_log)
    correct   = total - word_errs
    wpm       = int((total / elapsed) * 60)
    acc       = (correct / max(total, 1)) * 100
    grade, marks = calc_grade(wpm, acc)
    msg = random.choice(GRADE_MESSAGES.get(grade, ["Well done!"]))

    # Char error detail for each word
    enriched_log = []
    for entry in word_log:
        typed  = entry["typed"]
        target = entry["target"]
        cerrs  = get_char_errors(typed, target)
        enriched_log.append({**entry, "char_errors": cerrs, "n_char_err": len(cerrs)})

    return jsonify({
        "wpm": wpm,
        "accuracy": round(acc, 1),
        "elapsed": round(elapsed, 1),
        "word_errors": word_errs,
        "char_errors": char_errs,
        "grade": grade,
        "marks": marks,
        "message": msg,
        "word_log": enriched_log,
        "total_words": total,
        "correct_words": correct,
    })

@app.route("/api/levels")
def get_levels():
    return jsonify({"levels": list(SENTENCES.keys())})

if __name__ == "__main__":
    app.run(debug=True)
