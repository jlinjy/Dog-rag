import pytest

from app.breed_matching import build_name_index, find_breeds

ROWS = [
    ("Bulldog", "bulldog"),
    ("French Bulldog", "french_bulldog"),
    ("American Bulldog", "american_bulldog"),
    ("Boston Terrier", "boston_terrier"),
    ("Poodle", "poodle"),
    ("Toy Poodle", "poodle"),
    ("Miniature Poodle", "poodle"),
    ("Standard Poodle", "poodle"),
    ("Belgian Malinois", "belgian_shepherd"),
    ("Belgian Tervuren", "belgian_shepherd"),
    ("German Shepherd", "german_shepherd"),
    ("Flat-Coated Retriever", "flat_coated_retriever"),
    ("Golden Retriever", "golden_retriever"),
    ("Pug", "pug"),
    ("Siberian Husky", "siberian_husky"),
    ("Chihuahua", "chihuahua"),
]
INDEX = build_name_index(ROWS)


@pytest.mark.parametrize("query, expected", [
    ("Compare a French Bulldog and a Boston Terrier", ["french_bulldog", "boston_terrier"]),
    ("Is a bulldog calmer than a french bulldog?", ["bulldog", "french_bulldog"]),
    ("Compare a Belgian Malinois and a German Shepherd", ["belgian_shepherd", "german_shepherd"]),
    ("belgian shepherd vs german shepherd", ["belgian_shepherd", "german_shepherd"]),
    ("Toy poodle vs standard poodle: what's different?", ["poodle"]),
    ("Why are police dogs commonly German Shepherds?", ["german_shepherd"]),
    ("flat coated retriever or golden retriever?", ["flat_coated_retriever", "golden_retriever"]),
    ("Flat-Coated Retriever or Pug?", ["flat_coated_retriever", "pug"]),
    ("Is a pugnacious dog a good pet?", []),
    ("Which is better suited to a hot climate, a Siberian Husky or a Chihuahua?",
     ["siberian_husky", "chihuahua"]),
])
def test_find_breeds(query, expected):
    slugs, _ = find_breeds(query, INDEX)
    assert slugs == expected


def test_rest_has_breed_names_removed():
    _, rest = find_breeds("Which is better suited to a hot climate, a Siberian Husky or a Chihuahua?", INDEX)
    assert rest == "which is better suited to a hot climate a or a"
