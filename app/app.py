import os
import json
import socket
from string import Template
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import anthropic

load_dotenv()

app = Flask(__name__)

# Load API key from environment (injected by Kubernetes secret)
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

if not ANTHROPIC_API_KEY:
    raise RuntimeError(
        "ANTHROPIC_API_KEY missing. Export it locally or provide it via your container platform."
    )

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SLIDE_PROMPT = Template("""You are a technical presentation expert. Given a description of a software project, generate a structured slide deck.

Return ONLY valid JSON (no markdown, no explanation) in this exact format:
{
  "title": "Project name",
  "subtitle": "One line description",
  "slides": [
    {
      "title": "Slide title",
      "type": "architecture|techstack|decisions|tradeoffs|deployment",
      "bullets": ["Point 1", "Point 2", "Point 3"],
      "note": "A speaker note — what to say when presenting this slide"
    }
  ]
}

Generate exactly 5 slides covering:
1. Architecture Overview — what the system does and how the pieces connect
2. Tech Stack Breakdown — each technology and why it was chosen
3. Key Engineering Decisions — the most important choices made
4. Tradeoffs & Alternatives — what was considered, what was rejected and why
5. Deployment & Ops Story — how it runs in production

Keep bullets concise (max 12 words each). Make speaker notes conversational and confident.
Project description: $description""")

DEMO_DATA = {
    "title": "Tech Interview Presenter",
    "subtitle": "Generate architecture decks from any project blurb in seconds",
    "slides": [
        {
            "title": "Architecture Overview",
            "type": "architecture",
            "bullets": [
                "Vanilla JS form posts project brief to Flask API (app/templates/index.html)",
                "Flask calls Anthropic Claude to craft JSON (app/app.py)",
                "Browser slideshow renders JSON as animated deck (app/templates/slideshow.html)"
            ],
            "note": "We keep the flow simple: UI → Flask → Claude → browser deck renderer."
        },
        {
            "title": "Tech Stack Breakdown",
            "type": "techstack",
            "bullets": [
                "Flask + Gunicorn power the backend (app/app.py, app/Dockerfile)",
                "Anthropic SDK + Claude Opus craft content (app/app.py)",
                "Vanilla JS sessionStorage drives the deck (app/templates/slideshow.html)"
            ],
            "note": "Everything stays lightweight so we can explain decisions quickly in interviews."
        },
        {
            "title": "Key Engineering Decisions",
            "type": "decisions",
            "bullets": [
                "JSON contract enforced in generate endpoint (app/app.py)",
                "Session storage keeps state client-side (app/templates/slideshow.html)",
                "Non-root Dockerfile keeps K8s happy (app/Dockerfile)"
            ],
            "note": "The focus is reliability: clear schema, stateless server, production-ready container."
        },
        {
            "title": "Tradeoffs & Alternatives",
            "type": "tradeoffs",
            "bullets": [
                "Skipped heavy frontend libs for speed",
                "Chose Claude over OSS LLMs for tone",
                "Single cluster demo vs multi-region rollout"
            ],
            "note": "We optimize for rapid interviews, so we accept fewer bells and whistles."
        },
        {
            "title": "Deployment & Ops Story",
            "type": "deployment",
            "bullets": [
                "Docker image runs via Gunicorn on 5001 (app/Dockerfile)",
                "Ansible boots Minikube and applies manifests (ansible/playbook.yml)",
                "K8s health endpoint exposes host + pod (app/app.py)"
            ],
            "note": "Demo shows containerized Flask app rolling out with Ansible + Minikube."
        }
    ]
}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    description = request.json.get("description", "").strip()

    if not description:
        return jsonify({"error": "No description provided"}), 400

    if len(description) < 20:
        return jsonify({"error": "Description too short — add more detail"}), 400

    try:
        prompt = SLIDE_PROMPT.substitute(description=description)

        message = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=2000,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )

        raw = message.content[0].text.strip()

        # Strip any accidental markdown code fences
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]

        slide_data = json.loads(raw)
        return jsonify(slide_data)

    except json.JSONDecodeError as e:
        return jsonify({"error": f"Failed to parse response: {e}"}), 500
    except anthropic.APIError as e:
        return jsonify({"error": f"Claude API error: {e}"}), 500


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "hostname": socket.gethostname(),
        "pod": os.environ.get("POD_NAME", "local")
    })

@app.route("/slideshow")
def slideshow():
    return render_template("slideshow.html")


@app.route("/demo")
def demo():
    return render_template("demo.html", demo_data=DEMO_DATA)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
