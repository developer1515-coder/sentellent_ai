import asyncio
from typing import Optional
from pydantic import BaseModel

from app.application.workers.celery_app import celery_app


class ExtractedFact(BaseModel):
    content: str
    category: str  # preference | fact | context | style | task
    confidence: float = 0.9
    tags: list[str] = []


class ExtractionResult(BaseModel):
    facts: list[ExtractedFact] = []


EXTRACTION_PROMPT = """Analyze the following content and extract factual information,
preferences, context clues, or behavioral patterns about the user.

Content:
{content}

Source: {source}

Return a JSON object with a "facts" key containing a list. Each fact must have:
- content: a clear, concise statement in third person ("User prefers...", "Project X is delayed...")
- category: one of [preference, fact, context, style, task]
- confidence: float 0.0-1.0
- tags: list of relevant keywords

Only extract facts that are genuinely meaningful and non-obvious. Do not invent facts.
Return exactly: {{"facts": [...]}}"""


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    name="workers.extract_facts",
)
def extract_and_store_facts(
    self,
    tenant_id: str,
    user_id: str,
    content: str,
    source: str,
    source_ref: Optional[str] = None,
) -> dict:
    try:
        return asyncio.run(
            _extract_facts_async(tenant_id, user_id, content, source, source_ref)
        )
    except Exception as exc:
        raise self.retry(exc=exc)


async def _extract_facts_async(
    tenant_id: str,
    user_id: str,
    content: str,
    source: str,
    source_ref: Optional[str],
) -> dict:
    from app.config import settings
    from uuid import UUID
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.memory_repository import MemoryRepository
    from app.domain.entities.memory import MemoryNode
    from app.application.workers.embedding_generation import generate_and_store_embedding
    import json

    prompt = EXTRACTION_PROMPT.format(content=content[:3000], source=source)

    raw = await _call_llm_for_extraction(prompt, settings)

    try:
        parsed = json.loads(raw)
        facts_raw = parsed.get("facts", [])
        result = ExtractionResult(facts=[ExtractedFact(**f) for f in facts_raw])
    except Exception:
        return {"status": "parse_error", "extracted": 0}

    if not result.facts:
        return {"status": "no_facts", "extracted": 0}

    async with AsyncSessionFactory() as session:
        repo = MemoryRepository(session)
        count = 0
        for fact in result.facts:
            try:
                node = MemoryNode(
                    tenant_id=UUID(tenant_id),
                    user_id=UUID(user_id),
                    content=fact.content,
                    category=fact.category,
                    source=source,
                    source_ref=source_ref,
                    confidence=fact.confidence,
                    tags=fact.tags,
                )
                saved = await repo.create(node)
                await session.commit()
                generate_and_store_embedding.delay(str(saved.id))
                count += 1
            except Exception as e:
                import logging
                logging.error(f"Error saving fact: {e}")
                continue

    return {"status": "done", "extracted": count}


async def _call_llm_for_extraction(prompt: str, settings) -> str:
    """Call the configured LLM provider for fact extraction. Returns raw JSON string."""
    if settings.LLM_PROVIDER.lower() == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import HumanMessage

        llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.1,
        )
        response = await llm.ainvoke([
            HumanMessage(content=prompt + "\n\nRespond ONLY with valid JSON, no markdown.")
        ])
        return response.content
    else:
        from openai import AsyncOpenAI
        kwargs: dict = {"api_key": settings.OPENAI_API_KEY}
        if settings.OPENAI_BASE_URL:
            kwargs["base_url"] = settings.OPENAI_BASE_URL
        client = AsyncOpenAI(**kwargs)
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        return response.choices[0].message.content

