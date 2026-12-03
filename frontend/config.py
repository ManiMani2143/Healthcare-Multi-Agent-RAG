
import os
from pathlib import Path


# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
ASSETS_DIR = FRONTEND_DIR / "assets"
CSS_FILE = ASSETS_DIR / "style.css"

# Application configuration
APP_TITLE = "Healthcare AI Assistant"
APP_SUBTITLE = "Multi-Agent RAG Chatbot"
APP_ICON = "🏥"
APP_VERSION = "1.0.0"

# Backend API configuration
API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

API_TIMEOUT = 420.0
HEALTH_TIMEOUT = 10.0

# API endpoints
ASK_ENDPOINT = "/ask"
CLAIMS_ENDPOINT = "/claims"
DOCUMENTS_ENDPOINT = "/documents"
HEALTH_ENDPOINT = "/health"

# Chat configuration
MAX_QUESTION_LENGTH = 2000

WELCOME_MESSAGE = (
    "Hello! I am your Healthcare AI Assistant. "
    "I can help you with insurance policies, "
    "patient records, claims and claim guidelines."
)

# Claims configuration
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

CLAIM_STATUSES = [
    "All",
    "Approved",
    "Pending",
    "Rejected"
]

# Frontend navigation
NAVIGATION_OPTIONS = [
    "Chat Assistant",
    "Claims Explorer",
    "Documents",
    "Analytics Dashboard"
]

# Suggested chatbot questions
SUGGESTED_QUESTIONS = [
    "Show approved claims",
    "Show pending claims",
    "Show rejected claims",
    "Show patient P105",
    "Which patients have no claims?",
    "What is the waiting period for pre-existing conditions?",
    "What documents are required for claim submission?",
    "Show rejected claims and their appeal deadline"
]

# Application disclaimer
DISCLAIMER = (
    "This application uses synthetic healthcare data "
    "for demonstration purposes only. "
    "Do not enter real patient or personal information."
)


if __name__ == "__main__":
    print("=" * 60)
    print("FRONTEND CONFIGURATION")
    print("=" * 60)

    print(f"Application: {APP_TITLE}")
    print(f"Version: {APP_VERSION}")
    print(f"API URL: {API_BASE_URL}")
    print(f"API Timeout: {API_TIMEOUT} seconds")
    print(f"Frontend Directory: {FRONTEND_DIR}")
    print(f"CSS File: {CSS_FILE}")
    print(f"Suggested Questions: {len(SUGGESTED_QUESTIONS)}")
    print(f"Navigation Options: {len(NAVIGATION_OPTIONS)}")

    print("\nFrontend configuration loaded successfully.")
