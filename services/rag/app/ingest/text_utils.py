import re
import unicodedata

def slugify(name: str) -> str:
    """Make a safe filename / id from a breed name, e.g. "Golden Retriever" -> "golden_retriever".
    Corpus files (and so chunks.breed) and dog_breeds.slug both use this."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^\w\s-]", "", name).strip().lower()
    return re.sub(r"[\s-]+", "_", name) or "unknown"


# Breeds whose Wikipedia article is shared with another breed (the page redirects),
# mapped to the one slug their article is stored under. Without this the same
# article gets embedded once per breed and fills retrieval results with copies.
SLUG_ALIASES = {
    "toy_poodle": "poodle",
    "miniature_poodle": "poodle",
    "standard_poodle": "poodle",
    "belgian_malinois": "belgian_shepherd",
    "belgian_tervuren": "belgian_shepherd",
}


def breed_slug(name: str) -> str:
    """Slug that a breed's article is stored under (chunks.breed / dog_breeds.slug)."""
    slug = slugify(name)
    return SLUG_ALIASES.get(slug, slug)


STOP_SECTIONS = ["References", "See also", "External links", "Notes", "Citations"]

def clean_article(text: str) -> str:
    """Drop reference/citation tail, matching '== References ==' style headers,
    but only when they appear in the back half of the article."""
    lines = text.splitlines()
    n = len(lines)
    for i, line in enumerate(lines):
        header = line.strip().strip("=").strip()
        if header in STOP_SECTIONS:
            return "\n".join(lines[:i])
    return text


def chunk_text(text, chunk_size, chunk_overlap):
    """Split text into chunks of specified size with overlap."""
    words = text.split()
    if not words:
        return []
    chunks, start = [], 0
    step = chunk_size - chunk_overlap
    while start < len(words):
        chunk = " ".join(words[start: start + chunk_size]).strip()
        if len(chunk) > 50:
            chunks.append(chunk)
        start += step
    return chunks
