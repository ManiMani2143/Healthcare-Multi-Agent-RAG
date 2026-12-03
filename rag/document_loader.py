
from pathlib import Path
from pypdf import PdfReader

# Configure document directory
BASE = Path(__file__).resolve().parent.parent
DOCS = BASE / "documents"


# Extract text from PDF files
def load_pdf(file_path):

    documents = []

    reader = PdfReader(str(file_path))

    for page_number, page in enumerate(
        reader.pages, start=1
    ):

        text = page.extract_text() or ""

        if text.strip():

            documents.append({
                "text": text.strip(),
                "source": file_path.name,
                "page": page_number,
                "file_type": "PDF"
            })

    return documents


# Extract text from TXT files
def load_txt(file_path):

    text = file_path.read_text(
        encoding="utf-8"
    )

    if not text.strip():
        return []

    return [{
        "text": text.strip(),
        "source": file_path.name,
        "page": None,
        "file_type": "TXT"
    }]


# Load all supported documents
def load_documents(directory=DOCS):

    directory = Path(directory)

    if not directory.exists():
        raise FileNotFoundError(
            f"Directory not found: {directory}"
        )

    all_documents = []

    for file_path in sorted(directory.iterdir()):

        if not file_path.is_file():
            continue

        try:

            if file_path.suffix.lower() == ".pdf":

                documents = load_pdf(file_path)
                all_documents.extend(documents)

                print(f"Loaded PDF: {file_path.name}")

            elif file_path.suffix.lower() == ".txt":

                documents = load_txt(file_path)
                all_documents.extend(documents)

                print(f"Loaded TXT: {file_path.name}")

        except Exception as error:

            raise RuntimeError(
                f"Error loading {file_path.name}: {error}"
            ) from error

    if not all_documents:
        raise ValueError("No readable documents found")

    return all_documents


# Test document loader independently
if __name__ == "__main__":

    documents = load_documents()

    print("\nDOCUMENT EXTRACTION SUMMARY")
    print("-" * 50)

    for document in documents:

        print("\nSource:", document["source"])
        print("File Type:", document["file_type"])
        print("Page:", document["page"])
        print("Characters:", len(document["text"]))

        print("\nContent Preview:")
        print(document["text"][:300])

        print("-" * 50)

    print("\nTotal source files:", len({
        doc["source"] for doc in documents
    }))

    print("Total document records:", len(documents))

    print("Document extraction completed successfully!")
