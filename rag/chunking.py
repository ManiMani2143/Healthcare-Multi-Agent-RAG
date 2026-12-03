
from rag.document_loader import load_documents


CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


def split_text(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk configuration")

    # Normalize unnecessary whitespace
    text = " ".join(text.split())

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        # Avoid splitting words wherever possible
        if end < len(text):

            boundary = text.rfind(" ", start, end)

            if boundary > start + overlap:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        # Maintain overlap between chunks
        next_start = end - overlap

        if overlap > 0:

            boundary = text.rfind(
                " ", start + 1, next_start + 1
            )

            if boundary > start:
                next_start = boundary + 1

        start = max(start + 1, next_start)

    return chunks


def create_chunks(
    documents,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    all_chunks = []

    for document in documents:

        text_chunks = split_text(
            document["text"],
            chunk_size,
            overlap
        )

        for index, text in enumerate(
            text_chunks, start=1
        ):

            chunk = {
                "chunk_id": f"CHUNK_{len(all_chunks) + 1:04d}",
                "text": text,
                "source": document["source"],
                "page": document["page"],
                "file_type": document["file_type"],
                "chunk_number": index
            }

            all_chunks.append(chunk)

    return all_chunks


# Test chunking independently
if __name__ == "__main__":

    documents = load_documents()

    chunks = create_chunks(documents)

    print("\nCHUNKING SUMMARY")
    print("-" * 50)

    print("Chunk Size:", CHUNK_SIZE)
    print("Target Overlap:", CHUNK_OVERLAP)
    print("Total Documents:", len(documents))
    print("Total Chunks:", len(chunks))

    for chunk in chunks:

        print("\nChunk ID:", chunk["chunk_id"])
        print("Source:", chunk["source"])
        print("Page:", chunk["page"])
        print("Chunk Number:", chunk["chunk_number"])
        print("Characters:", len(chunk["text"]))

        print("\nContent:")
        print(chunk["text"])

        print("-" * 50)

    assert chunks, "No chunks generated"

    assert all(
        0 < len(chunk["text"]) <= CHUNK_SIZE
        for chunk in chunks
    ), "Invalid chunk length"

    print("\nChunk validation successful!")
    print("Text chunking completed successfully!")
