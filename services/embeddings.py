# services/embeddings.py

from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)

index = None
chunks = []


def create_chunks(
    text,
    chunk_size=1000
):
    """
    Split repository text into chunks
    """

    result = []

    for i in range(
        0,
        len(text),
        chunk_size
    ):

        chunk = text[
            i:i + chunk_size
        ]

        result.append(chunk)

    return result


def build_index(text):

    global index
    global chunks

    chunks = create_chunks(text)

    embeddings = model.encode(
        chunks
    )

    embeddings = np.array(
        embeddings,
        dtype=np.float32
    )

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatL2(
        dimension
    )

    index.add(
        embeddings
    )


def search(
    query,
    k=5
):

    global index
    global chunks

    if index is None:
        return []

    query_embedding = model.encode(
        [query]
    )

    query_embedding = np.array(
        query_embedding,
        dtype=np.float32
    )

    distances, indices = index.search(
        query_embedding,
        k
    )

    results = []

    for idx in indices[0]:

        if idx < len(chunks):

            results.append(
                chunks[idx]
            )

    return results