import os
import random
import re
from difflib import SequenceMatcher
from typing import Dict, List

from flask import Flask, render_template, request, session

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

RIDDLES: List[Dict[str, List[str]]] = [
    {
        "prompt": "I speak without a mouth and hear without ears. I have nobody, but I come alive with the wind. What am I?",
        "answers": ["echo"],
        "keywords": ["sound", "repeat", "reflection"]
    },
    {
        "prompt": "The more of this there is, the less you see. What is it?",
        "answers": ["darkness"],
        "keywords": ["night", "shade", "shadow"]
    },
    {
        "prompt": "What has keys but can’t open locks?",
        "answers": ["piano", "keyboard"],
        "keywords": ["music", "instrument", "notes"]
    },
    {
        "prompt": "I’m light as a feather, yet the strongest person can’t hold me for five minutes. What am I?",
        "answers": ["breath", "your breath"],
        "keywords": ["air", "oxygen", "inhale"]
    },
    {
        "prompt": "What gets wetter the more it dries?",
        "answers": ["towel"],
        "keywords": ["bath", "dry", "cloth"]
    },
    {
        "prompt": "What has a head, a tail, is brown, and has no legs?",
        "answers": ["penny", "coin"],
        "keywords": ["money", "currency", "copper"]
    },
    {
        "prompt": "What can you break, even if you never pick it up or touch it?",
        "answers": ["promise"],
        "keywords": ["word", "oath", "commitment"]
    },
    {
        "prompt": "What has one eye but can’t see?",
        "answers": ["needle"],
        "keywords": ["sew", "thread", "stitch"]
    },
    {
        "prompt": "What has many teeth but can’t bite?",
        "answers": ["comb"],
        "keywords": ["hair", "brush", "groom"]
    },
    {
        "prompt": "What is always in front of you but can’t be seen?",
        "answers": ["future"],
        "keywords": ["time", "tomorrow", "ahead"]
    }
]

def normalize_text(text: str) -> str:
    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    return " ".join(tokens)


def expand_answer_set(base_answers: List[str]) -> List[str]:
    expanded = set()
    for answer in base_answers:
        normalized_answer = normalize_text(answer)
        expanded.add(normalized_answer)
        expanded.add(normalized_answer.replace(" ", ""))
    return list(expanded)


def evaluate_answer(user_input: str, answer_data: Dict[str, List[str]]) -> Dict[str, str]:
    normalized_input = normalize_text(user_input)
    compact_input = normalized_input.replace(" ", "")
    if not normalized_input:
        return {"status": "incorrect", "message": "Not quite. Try again.", "score": "0"}
    candidates = expand_answer_set(answer_data["answers"])
    keyword_match = any(keyword in normalized_input for keyword in answer_data["keywords"])
    best_score = 0
    for candidate in candidates:
        score = int(SequenceMatcher(None, normalized_input, candidate).ratio() * 100)
        score = max(score, int(SequenceMatcher(None, compact_input, candidate).ratio() * 100))
        if score > best_score:
            best_score = score
    if best_score >= 88:
        status = "correct"
        message = "Correct!"
    elif best_score >= 70 or keyword_match:
        status = "close"
        message = "Close! Think again."
    else:
        status = "incorrect"
        message = "Not quite. Try again."
    return {"status": status, "message": message, "score": str(best_score)}


def get_current_riddle() -> Dict[str, List[str]]:
    riddle_id = session.get("riddle_id")
    if riddle_id is None or riddle_id >= len(RIDDLES):
        riddle_id = random.randrange(len(RIDDLES))
        session["riddle_id"] = riddle_id
    return RIDDLES[riddle_id]


def get_score() -> int:
    return session.get("score", 0)


def increment_score():
    session["score"] = get_score() + 1


def get_hint(riddle: Dict[str, List[str]]) -> str:
    if riddle["keywords"]:
        return random.choice(riddle["keywords"])
    return "No hint available"


@app.route("/", methods=["GET", "POST"])
def index():
    feedback = None
    hint = None
    score = get_score()
    riddle = get_current_riddle()
    if request.method == "POST":
        if request.form.get("skip"):
            session.pop("riddle_id", None)
            riddle = get_current_riddle()
        elif request.form.get("hint"):
            hint = get_hint(riddle)
        else:
            user_answer = request.form.get("answer", "")
            feedback = evaluate_answer(user_answer, riddle)
            if feedback["status"] == "correct":
                increment_score()
                score = get_score()
                session.pop("riddle_id", None)
                riddle = get_current_riddle()
    return render_template("index.html", riddle=riddle, feedback=feedback, hint=hint, score=score)


if __name__ == "__main__":
    app.run(debug=True)
