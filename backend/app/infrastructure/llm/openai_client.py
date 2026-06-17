"""
Embedding generation using Google's text-embedding model.
Replaces the OpenAI embedding client so the app works without an OpenAI key.
"""
from app.config import settings


async def generate_embedding(text: str) -> list[float]:
    """Generate a vector embedding using Google's embedding model via LangChain."""
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=settings.GEMINI_API_KEY,
    )
    return await embeddings.aembed_query(text)
