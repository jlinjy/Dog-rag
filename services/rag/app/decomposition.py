import psycopg2

from app.breed_matching import build_name_index, find_breeds
from app.retrieval import conn, retrieve, TOP_K


def breed_name_index() -> dict[str, str]:
  """Breed names -> slug, from dog_breeds. Falls back to the slugs in chunks if that table is missing."""
  cur = conn.cursor()
  try:
    cur.execute("SELECT breed, slug FROM dog_breeds")
    rows = cur.fetchall()
  except psycopg2.errors.UndefinedTable:
    conn.rollback()  # clear the failed statement so the connection stays usable
    cur.execute("SELECT DISTINCT breed, breed FROM chunks")
    rows = cur.fetchall()
  return build_name_index(rows)


def query_decomposition(query: str, k=TOP_K, k_per_breed = 3):
  """ Detect which breeds the question names, make one sub-query per breed.

  Breeds are matched by name from dog_breeds (e.g. "toy poodle" -> poodle,
  "belgian malinois" -> belgian_shepherd), so breeds sharing an article count once.
  Each sub-query is "<breed> <rest of the question>" (breed names removed),
  searched only within that breed's chunks, so it finds the breed's chunks that
  are relevant to the question rather than just its intro.
  k_per_breed is a minimum; with a larger k each breed gets k // n_breeds chunks.
  """
  breeds_in_q, rest = find_breeds(query, breed_name_index())

  if len(breeds_in_q) < 2:
    # do normal retrieval
    return retrieve(query, k)

  per_breed = max(k_per_breed, k // len(breeds_in_q))
  all_chunks = []
  for b in breeds_in_q:
    sub_query = f"{b.replace('_', ' ')} {rest}"
    all_chunks.extend(retrieve(sub_query, per_breed, breed=b))

  return all_chunks
