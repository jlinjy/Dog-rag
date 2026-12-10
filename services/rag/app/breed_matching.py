"""Find which breeds a question mentions. Pure functions, no DB, so they're easy to test."""
import re


def normalize(text: str) -> str:
    """Lowercase and turn punctuation into spaces: "Flat-Coated Retriever" -> "flat coated retriever"."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def build_name_index(rows) -> dict[str, str]:
    """Map every way of naming a breed to its slug.

    rows: (breed name, slug) pairs from dog_breeds. Both the name ("toy poodle") and the
    slug text ("poodle", "belgian shepherd") are added, so shared slugs can be named too.
    """
    index = {}
    for name, slug in rows:
        for alias in (normalize(name), normalize(slug.replace("_", " "))):
            if alias:
                index.setdefault(alias, slug)
    return index


def find_breeds(query: str, name_index: dict[str, str]) -> tuple[list[str], str]:
    """Return (slugs mentioned in the query in order of appearance, query with breed names removed).

    Longer names are matched first and their words are consumed, so "french bulldog" isn't
    also counted as "bulldog". Matches are whole words, with an optional plural "s"/"es"
    ("poodles"). Names that share a slug ("toy poodle", "poodle") count once.
    """
    text = normalize(query)
    found = []  # (position, slug)
    for name in sorted(name_index, key=len, reverse=True):
        pattern = re.compile(rf"\b{re.escape(name)}(?:e?s)?\b")
        for m in pattern.finditer(text):
            found.append((m.start(), name_index[name]))
        # blank the match out (same length, so earlier positions stay valid)
        text = pattern.sub(lambda m: " " * len(m.group()), text)

    slugs = list(dict.fromkeys(slug for _, slug in sorted(found)))
    rest = " ".join(text.split())
    return slugs, rest
