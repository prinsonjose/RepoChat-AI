import os
from huggingface_hub import InferenceClient
from dotenv import load_dotenv

load_dotenv()

HF_API_KEY = os.getenv("HF_API_KEY", "")
HF_MODEL   = os.getenv("HF_MODEL", "Qwen/Qwen2.5-Coder-7B-Instruct")


def query_hf(system_prompt: str, user_prompt: str, max_new_tokens: int = 512) -> str:
    """
    Query the HuggingFace Inference API using chat.completions.create.
    Uses InferenceClient with the Qwen coder model.
    """
    if not HF_API_KEY:
        return (
            "⚠️ HF_API_KEY is not set in your .env file. "
            "Please add your Hugging Face API token to get AI responses."
        )

    try:
        client = InferenceClient(
            token=HF_API_KEY,
        )

        response = client.chat.completions.create(
            model=HF_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_new_tokens,
            temperature=0.4,
            top_p=0.9,
        )

        answer = response.choices[0].message.content
        if not answer:
            return "⚠️ The model returned an empty response. Try rephrasing your question."
        return answer.strip()

    except Exception as e:
        err = str(e)

        if "loading" in err.lower() or "503" in err:
            return (
                "⚠️ The model is currently loading (cold start). "
                "Please wait 30–60 seconds and try again."
            )
        if "401" in err or "unauthorized" in err.lower():
            return "⚠️ Invalid HF API key. Please check your .env file."
        if "429" in err or "rate limit" in err.lower():
            return "⚠️ Rate limit reached. Please wait a moment before asking again."
        if "not supported" in err.lower() or "400" in err:
            return (
                f"⚠️ Model '{HF_MODEL}' is not available on the free HF Inference API. "
                "Try setting HF_MODEL=Qwen/Qwen2.5-Coder-7B-Instruct in your .env file."
            )
        if "quota" in err.lower() or "billing" in err.lower():
            return (
                "⚠️ Your HF account has exceeded its free quota. "
                "Try again later or upgrade your plan."
            )

        return f"⚠️ Error contacting AI model: {err}"