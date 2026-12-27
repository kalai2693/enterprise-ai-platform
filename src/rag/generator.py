
import httpx


OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
MODEL_NAME = "qwen2.5:7b"


async def generate_answer(
    question: str,
    context: str,
) -> str:

    if not question.strip():
        raise ValueError("Question cannot be empty")

    if not context.strip():
        return "No relevant information was found in the documents."

    prompt = f"""
You are an enterprise knowledge assistant.

Answer the user's question using ONLY the information
provided in the document context below.

If the answer is not available in the context,
say: "The uploaded documents do not contain this information."

Document context:
{context}

User question:
{question}

Answer:
"""

    async with httpx.AsyncClient(timeout=180.0) as client:
        response = await client.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
            },
        )

        response.raise_for_status()

        data = response.json()

    return data["response"].strip()
