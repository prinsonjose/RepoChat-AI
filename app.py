import os
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from services.github_loader import clone_repository
from services.zip_loader import extract_zip
from services.parser import generate_repository_context
from services.chat_engine import ask_repository, generate_project_summary
from services.embeddings import build_index


app = Flask(__name__)

UPLOAD_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "RepoChat-AI-uploads"))
REPO_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "RepoChat-AI-repositories"))
ALLOWED_EXTENSIONS = {"zip"}
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100 MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPO_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# In-memory repository context (single-user dev mode)
repository_context = ""
repository_name = ""


def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/status")
def status():
    """Health check and repo load status."""
    return jsonify({
        "status": "ok",
        "repository_loaded": bool(repository_context),
        "repository_name": repository_name,
    })


@app.route("/upload-zip", methods=["POST"])
def upload_zip():
    global repository_context, repository_name

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    file = request.files["file"]

    if not file or file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Only .zip files are allowed."}), 400

    filename = secure_filename(file.filename)
    zip_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(zip_path)

    extract_path = os.path.join(
        REPO_FOLDER, filename.replace(".zip", "")
    )

    try:
        extract_zip(zip_path, extract_path)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    try:
        repository_context = generate_repository_context(extract_path)
        repository_name = filename.replace(".zip", "")
        build_index(repository_context)
    except Exception as e:
        return jsonify({"error": f"Failed to analyze repository: {e}"}), 500

    file_count = sum(
        len(files)
        for _, _, files in os.walk(extract_path)
    )

    return jsonify({
        "message": "Repository uploaded and indexed successfully.",
        "repository_name": repository_name,
        "file_count": file_count,
    })


@app.route("/analyze-github", methods=["POST"])
def analyze_github():
    global repository_context, repository_name

    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request body."}), 400

    repo_url = data.get("url", "").strip()
    if not repo_url:
        return jsonify({"error": "Repository URL is required."}), 400

    # Derive a safe folder name from the URL
    repo_name = repo_url.rstrip("/").split("/")[-1]
    if repo_name.endswith(".git"):
        repo_name = repo_name[:-4]

    target_path = os.path.join(REPO_FOLDER, repo_name)

    try:
        clone_repository(repo_url, target_path)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    try:
        repository_context = generate_repository_context(target_path)
        repository_name = repo_name
        build_index(repository_context)
    except Exception as e:
        return jsonify({"error": f"Failed to analyze repository: {e}"}), 500

    file_count = sum(
        len(files)
        for _, _, files in os.walk(target_path)
    )

    return jsonify({
        "message": "Repository cloned and indexed successfully.",
        "repository_name": repository_name,
        "file_count": file_count,
    })


@app.route("/generate-summary", methods=["POST"])
def generate_summary():
    """Generate an AI-powered structured summary of the loaded repository."""
    global repository_context

    if not repository_context:
        return jsonify({
            "error": "No repository loaded. Please upload a ZIP or enter a GitHub URL first."
        }), 400

    try:
        summary = generate_project_summary(repository_context)
        return jsonify({"summary": summary})
    except Exception as e:
        return jsonify({"error": f"Failed to generate summary: {e}"}), 500


@app.route("/chat", methods=["POST"])
def chat():
    global repository_context

    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request body."}), 400

    question = data.get("question", "").strip()
    if not question:
        return jsonify({"error": "Question cannot be empty."}), 400

    try:
        answer = ask_repository(repository_context, question)
        return jsonify({"answer": answer})
    except Exception as e:
        return jsonify({
            "answer": f"⚠️ An error occurred while processing your question: {e}"
        }), 500


@app.errorhandler(413)
def request_entity_too_large(e):
    return jsonify({"error": "File too large. Maximum allowed size is 100 MB."}), 413


if __name__ == "__main__":
    app.run(
        debug=True,
        exclude_patterns=[
            "*uploads*",
            "*repositories*",
        ],
    )