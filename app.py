#Flask Backend Application File
import os
import re
import json
import requests
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

API_KEY = os.environ.get('GEMINI_API_KEY')

if not API_KEY:
    raise ValueError("API key is required. Please set the GEMINI_API_KEY environment variable.")

FEW_SHOT_EXAMPLES = {
    "junior": {
        "sample_question": "What is the difference between a list and a tuple in Python?",
        "note": "Tests difinitional/syntax knowledge. No system design, no tradeoffs."
    },
    "mid": {
        "sample_question": "You have a Flask endpoint that's slow under load. Walk me through how you'd diagnose the bottleneck.",
        "note": "Tests applied debugging process, not just difinitions."
    },
    "senior": {
        "sample_question": "How would you design a rate limiter for a public API serving 10,000 requests/second, and what tradeoffs would you make between accuracy and memory?",
        "note": "Tests system design judgement and explicit tradeoff reasoning."
    }
}

def build_prompt(job_title: str, tier: str) -> str:
    example = FEW_SHOT_EXAMPLES[tier]
    return f""" You are an interview question generator for technical hiring.
    TIER: {tier}
    EXAMPLE QUESTION FOR THIS TIER: "{example['sample_question']}"
    WHY THIS EXAMPLE FITS THE TIER: {example['note']}

    Generate exactly 10 interview questions for a "{job_title}" role at the {tier} tier. Match the DEPTH and STYLE of the example question above - 
    do not just make questions longer or shorter, match the kind of thinking being tested.

    Return ONLY valid JSON, no markdown fences, no commentary, in exactly this shape:
    {{
        "questions": ["question 1", "question 2", ...]
    }}
    """

def call_gemini(prompt:str) -> dict:
    client = genai.Client()
    interaction = client.interactions.create(
        model='gemini-3.5-flash',
        input = prompt
    )

    data = interaction.output_text
    if isinstance(data, list):
        raw_text = "\n".join(data).strip()
    else:
        raw_text = data.strip() if data else ""

    return parse_model_json(raw_text)

def parse_model_json(raw_text:str)->dict:
    cleaned = re.sub(r"^```(?:json)?|```$", "", raw_text.strip(), flags=re.MULTILINE).strip()
    try:
        parsed = json.loads(cleaned)
        if "questions" not in parsed or not isinstance(parsed["questions"], list):
            raise ValueError("Missing or malformed 'questions' keys")
        return parsed
    except(json.JSONDecodeError, ValueError) as e:
        return {"questions": [], "error": f"Parse error: {e}. Raw: {raw_text[:300]}"}

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True, port=5001)