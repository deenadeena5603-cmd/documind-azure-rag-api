from app.core.config import Settings
from app.core.guardrails import extract_citations


class RagGenerator:
    """Generates grounded answers with inline citations."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.backend = settings.ai_backend.lower()
        self._openai = None
        if self.backend == "azure":
            from openai import AzureOpenAI

            self._openai = AzureOpenAI(
                azure_endpoint=settings.azure_openai_endpoint,
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
            )

    def generate(self, query: str, contexts: list[dict]) -> dict:
        if not contexts:
            return {
                "answer": "I could not find relevant information in the indexed documents.",
                "citations": [],
            }

        if self.backend == "local":
            snippets = [f"{c['text']} [{c['chunk_id']}]" for c in contexts]
            answer = "Based on the retrieved documents: " + " ".join(snippets)
            return {
                "answer": answer,
                "citations": extract_citations(answer),
            }

        formatted_context = "\n\n".join(
            f"[{c['chunk_id']}] {c['text']}" for c in contexts
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an enterprise AI assistant. Answer ONLY using the provided context. "
                    "Cite every claim using the exact bracketed ID like [source#0]."
                ),
            },
            {
                "role": "user",
                "content": f"Context:\n{formatted_context}\n\nQuestion: {query}",
            },
        ]
        resp = self._openai.chat.completions.create(
            model=self.settings.azure_openai_chat_deployment,
            messages=messages,
            temperature=0.1,
        )
        answer = resp.choices[0].message.content or ""
        return {
            "answer": answer,
            "citations": extract_citations(answer),
        }
