import re
from services.embeddings import search
from services.hf_client import query_hf


def _clean_response(text: str) -> str:
    """Strip common model artifacts from generated text."""
    text = text.strip()
    # Remove repeated newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Strip any leftover [INST] / [/INST] tokens
    text = re.sub(r'\[/?INST\]', '', text).strip()
    return text


def ask_repository(repository_context: str, question: str) -> str:
    """
    Search for relevant chunks from the repository and answer
    the user's question using the Hugging Face LLM.
    """
    if not repository_context:
        return (
            "No repository has been loaded yet. "
            "Please upload a ZIP file or enter a GitHub URL first."
        )

    relevant_chunks = search(question, k=5)

    if not relevant_chunks:
        return (
            "I couldn't find relevant information in the repository to answer "
            "your question. Try rephrasing or ask something else."
        )

    context = "\n\n---\n\n".join(relevant_chunks)

    system_prompt = (
        "You are RepoChat-AI, an expert software engineer. "
        "Answer the user's question using ONLY the provided repository context. "
        "Be concise, accurate, and structured in your reply. "
        "If the answer is not in the context, say so clearly."
    )

    user_prompt = (
        f"Repository Context:\n{context}\n\n"
        f"Question: {question}"
    )

    answer = query_hf(system_prompt, user_prompt, max_new_tokens=400)
    return _clean_response(answer)


def generate_project_summary(repository_context: str) -> str:
    """
    Generate a structured AI summary of the repository including
    tech stack, purpose, architecture, and how to use it.
    """
    if not repository_context:
        return "No repository context available to summarize."

    # Use first 5000 chars to fit within context window
    snippet = repository_context[:5000]

    system_prompt = (
        "You are RepoChat-AI, an expert software engineer. "
        "Analyze the provided repository files and provide a comprehensive, structured summary."
    )

    user_prompt = (
        "Analyze the repository files below and provide a comprehensive summary with these sections:\n\n"
        "**📦 Project Overview** — What this project does in 2-3 sentences.\n"
        "**🛠️ Tech Stack** — All languages, frameworks, libraries, and tools used.\n"
        "**🏗️ Architecture** — How the code is organized and the main components.\n"
        "**🚀 How to Use** — Key entry points and how to run the project.\n"
        "**💡 Notable Features** — Any interesting or standout aspects.\n\n"
        f"Repository Files:\n{snippet}"
    )

    summary = query_hf(system_prompt, user_prompt, max_new_tokens=600)
    return _clean_response(summary)
