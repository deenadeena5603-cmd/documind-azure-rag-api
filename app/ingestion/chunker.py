from dataclasses import dataclass


@dataclass
class DocumentChunk:
    chunk_id: str
    source: str
    index: int
    text: str


def chunk_text(
    text: str,
    source: str,
    chunk_size: int = 400,
    overlap: int = 50,
) -> list[DocumentChunk]:
    """Split text into overlapping word-boundary-friendly chunks."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    chunks: list[DocumentChunk] = []
    start = 0
    idx = 0
    step = max(1, chunk_size - overlap)

    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        snippet = cleaned[start:end].strip()
        if snippet:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{source}#{idx}",
                    source=source,
                    index=idx,
                    text=snippet,
                )
            )
            idx += 1
        if end == len(cleaned):
            break
        start += step

    return chunks
