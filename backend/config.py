
from pathlib import Path
import os


# Project directory

BASE_DIR = Path(__file__).resolve().parent.parent


# Application configuration

APP_NAME = "Healthcare Multi-Agent RAG API"

APP_VERSION = "1.0.0"

APP_DESCRIPTION = (
    "Multi-Agent RAG API for synthetic healthcare "
    "insurance policies, patients and claims."
)


# Server configuration

HOST = os.getenv("API_HOST", "127.0.0.1")

PORT = int(os.getenv("API_PORT", "8000"))


# Project directories

DATA_DIR = BASE_DIR / "data"

DOCUMENTS_DIR = BASE_DIR / "documents"

PROCESSED_DIR = BASE_DIR / "processed"

VECTOR_STORE_DIR = BASE_DIR / "vector_store"

REPORTS_DIR = BASE_DIR / "reports"


# Dataset paths

PATIENTS_FILE = DATA_DIR / "Patients.csv"

CLAIMS_FILE = DATA_DIR / "Claims.csv"

POLICIES_FILE = DATA_DIR / "Insurance_Policies.csv"


# Vector database paths

FAISS_INDEX_FILE = VECTOR_STORE_DIR / "healthcare.index"

METADATA_FILE = VECTOR_STORE_DIR / "metadata.json"


# LLM configuration

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:3b"
)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434"
)

OLLAMA_TRANSPORT = os.getenv(
    "OLLAMA_TRANSPORT",
    "windows_curl"
)


# API validation settings

MAX_QUESTION_LENGTH = 2000

DEFAULT_PAGE_SIZE = 20

MAX_PAGE_SIZE = 100


# Supported claim statuses

VALID_CLAIM_STATUSES = [
    "Approved",
    "Pending",
    "Rejected"
]


# Supported document formats

SUPPORTED_DOCUMENT_TYPES = {
    ".pdf",
    ".txt"
}


# Frontend configuration

ALLOWED_ORIGINS = [
    "http://localhost:8501",
    "http://127.0.0.1:8501"
]


def validate_project_files():

    required_files = [
        PATIENTS_FILE,
        CLAIMS_FILE,
        POLICIES_FILE,
        FAISS_INDEX_FILE,
        METADATA_FILE
    ]

    missing_files = [
        str(file)
        for file in required_files
        if not file.is_file()
    ]

    return {
        "valid": len(missing_files) == 0,
        "missing_files": missing_files
    }


if __name__ == "__main__":

    print("=" * 60)

    print("BACKEND CONFIGURATION VALIDATION")

    print("=" * 60)

    print("Application:", APP_NAME)

    print("Version:", APP_VERSION)

    print("Project directory:", BASE_DIR)

    print("Host:", HOST)

    print("Port:", PORT)

    print("LLM model:", OLLAMA_MODEL)

    print("LLM transport:", OLLAMA_TRANSPORT)

    print("\nChecking required files...")

    result = validate_project_files()

    if result["valid"]:

        print("All required project files are available.")

        print("Backend configuration validated successfully!")

    else:

        print("Missing project files:")

        for file in result["missing_files"]:

            print(file)

        raise SystemExit(1)
