
import json
import math
import time
import logging
import subprocess
import urllib.request

import pandas as pd

from datetime import datetime, timezone
from threading import Lock

from agents.supervisor_agent import SupervisorAgent
from agents.base_agent import AgentResponse

from backend.config import (
    APP_NAME,
    APP_VERSION,
    CLAIMS_FILE,
    DOCUMENTS_DIR,
    METADATA_FILE,
    OLLAMA_MODEL,
    OLLAMA_URL,
    OLLAMA_TRANSPORT,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    VALID_CLAIM_STATUSES,
    SUPPORTED_DOCUMENT_TYPES,
    validate_project_files
)

from backend.schemas import (
    AskResponse,
    ClaimsResponse,
    DocumentsResponse,
    HealthResponse
)


logger = logging.getLogger(__name__)


class HealthcareService:

    def __init__(self, supervisor=None):

        print("Initializing Healthcare Backend Service...")

        self.supervisor = (
            supervisor
            if supervisor is not None
            else SupervisorAgent()
        )

        self.agent_lock = Lock()

        print("Healthcare Backend Service initialized successfully")


    # UTC timestamp

    @staticmethod
    def get_timestamp():

        return datetime.now(timezone.utc).isoformat()


    # Process chatbot questions

    def ask(self, question):

        start_time = time.perf_counter()

        try:

            with self.agent_lock:

                response = self.supervisor.run(question)

            if not isinstance(response, AgentResponse):

                raise TypeError(
                    "Invalid Supervisor Agent response"
                )

            result = response.to_dict()

            # Avoid exposing internal error details

            if result["status"] == "error":

                logger.error(
                    "Agent processing failed: %s",
                    result.get("error")
                )

                result["error"] = "Agent processing failed"

            for item in result.get(
                "metadata", {}
            ).get("agent_details", []):

                if item.get("error"):

                    item["error"] = "Agent processing failed"

            result["response_time"] = round(
                time.perf_counter() - start_time,
                4
            )

            result["timestamp"] = self.get_timestamp()

            return AskResponse.model_validate(result)

        except Exception:

            logger.exception(
                "Unable to process chatbot question"
            )

            return AskResponse(
                agent_name="Healthcare Service",
                question=str(question),
                answer=(
                    "Unable to process your request. "
                    "Please try again."
                ),
                status="error",
                sources=[],
                error="Internal processing error",
                response_time=round(
                    time.perf_counter() - start_time,
                    4
                ),
                timestamp=self.get_timestamp()
            )


    # Retrieve claims with optional filters

    def get_claims(
        self,
        status=None,
        patient_id=None,
        policy_id=None,
        page=1,
        page_size=DEFAULT_PAGE_SIZE
    ):

        if page < 1:

            raise ValueError(
                "Page must be at least 1"
            )

        if not 1 <= page_size <= MAX_PAGE_SIZE:

            raise ValueError(
                f"Page size must be between "
                f"1 and {MAX_PAGE_SIZE}"
            )

        claims = pd.read_csv(CLAIMS_FILE)

        claims = claims.drop_duplicates()

        claims["Claim_Status"] = (
            claims["Claim_Status"]
            .str.strip()
            .str.title()
        )

        claims["Claim_Amount"] = pd.to_numeric(
            claims["Claim_Amount"],
            errors="raise"
        )

        filters = {}

        # Filter by claim status

        if status is not None:

            status = status.strip().title()

            if status not in VALID_CLAIM_STATUSES:

                raise ValueError(
                    "Invalid claim status. "
                    "Use Approved, Pending or Rejected."
                )

            claims = claims[
                claims["Claim_Status"] == status
            ]

            filters["status"] = status

        # Filter by patient ID

        if patient_id is not None:

            patient_id = patient_id.strip().upper()

            claims = claims[
                claims["Patient_ID"] == patient_id
            ]

            filters["patient_id"] = patient_id

        # Filter by policy ID

        if policy_id is not None:

            policy_id = policy_id.strip().upper()

            claims = claims[
                claims["Policy_ID"] == policy_id
            ]

            filters["policy_id"] = policy_id

        # Calculate filtered totals

        total_claims = len(claims)

        total_claim_amount = float(
            claims["Claim_Amount"].sum()
        )

        total_pages = math.ceil(
            total_claims / page_size
        )

        # Apply pagination

        start = (page - 1) * page_size

        end = start + page_size

        paginated_claims = claims.iloc[start:end]

        records = json.loads(
            paginated_claims.to_json(
                orient="records"
            )
        )

        return ClaimsResponse(
            status="success",
            total_claims=total_claims,
            returned_claims=len(records),
            total_claim_amount=total_claim_amount,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            filters=filters,
            claims=records
        )


    # Retrieve available documents

    def get_documents(self):

        if not DOCUMENTS_DIR.is_dir():

            raise FileNotFoundError(
                "Documents directory is unavailable"
            )

        indexed_documents = set()

        if METADATA_FILE.is_file():

            with open(
                METADATA_FILE,
                encoding="utf-8"
            ) as file:

                metadata = json.load(file)

            indexed_documents = {
                chunk["source"]
                for chunk in metadata.get("chunks", [])
            }

        documents = []

        for file in sorted(DOCUMENTS_DIR.iterdir()):

            if not file.is_file():

                continue

            if file.suffix.lower() not in (
                SUPPORTED_DOCUMENT_TYPES
            ):

                continue

            documents.append({
                "filename": file.name,
                "file_type": file.suffix.upper().lstrip("."),
                "size_bytes": file.stat().st_size,
                "indexed": file.name in indexed_documents
            })

        return DocumentsResponse(
            status="success",
            total_documents=len(documents),
            documents=documents
        )


    # Check Ollama availability

    def check_ollama(self):

        try:

            url = (
                OLLAMA_URL.rstrip("/")
                + "/api/tags"
            )

            if OLLAMA_TRANSPORT == "windows_curl":

                response = subprocess.run(
                    [
                        "curl.exe",
                        "--max-time", "5",
                        "--fail",
                        "-sS",
                        url
                    ],
                    capture_output=True,
                    text=True,
                    stdin=subprocess.DEVNULL,
                    timeout=10,
                    check=True
                )

                result = json.loads(
                    response.stdout
                )

            else:

                with urllib.request.urlopen(
                    url,
                    timeout=5
                ) as response:

                    result = json.loads(
                        response.read().decode("utf-8")
                    )

            models = [
                item.get("name", item.get("model"))
                for item in result.get("models", [])
            ]

            model_available = OLLAMA_MODEL in models

            return {
                "status": (
                    "healthy"
                    if model_available
                    else "degraded"
                ),
                "server_available": True,
                "model": OLLAMA_MODEL,
                "model_available": model_available
            }

        except Exception:

            return {
                "status": "unavailable",
                "server_available": False,
                "model": OLLAMA_MODEL,
                "model_available": False
            }


    # Application health check

    def get_health(self):

        project_files = validate_project_files()

        ollama = self.check_ollama()

        documents_available = DOCUMENTS_DIR.is_dir()

        if not project_files["valid"]:

            overall_status = "unhealthy"

        elif (
            ollama["status"] != "healthy"
            or not documents_available
        ):

            overall_status = "degraded"

        else:

            overall_status = "healthy"

        return HealthResponse(
            status=overall_status,
            application=APP_NAME,
            version=APP_VERSION,
            timestamp=self.get_timestamp(),
            components={
                "backend": {
                    "status": "healthy"
                },
                "project_files": {
                    "status": (
                        "healthy"
                        if project_files["valid"]
                        else "unavailable"
                    ),
                    "missing_file_count": len(
                        project_files["missing_files"]
                    )
                },
                "supervisor_agent": {
                    "status": "initialized"
                },
                "documents": {
                    "status": (
                        "healthy"
                        if documents_available
                        else "unavailable"
                    )
                },
                "ollama": ollama
            }
        )


# Service layer testing

def run_tests():

    print("\n" + "=" * 60)
    print("HEALTHCARE BACKEND SERVICE TESTING")
    print("=" * 60)

    service = HealthcareService()

    passed = 0
    failed = 0

    def check(name, condition):

        nonlocal passed, failed

        if condition:

            passed += 1
            print(f"{name}: PASSED")

        else:

            failed += 1
            print(f"{name}: FAILED")


    # Test 1 - All claims

    result = service.get_claims()

    check(
        "Test 1 - All claims",
        result.total_claims == 12
        and result.total_claim_amount == 557000
    )


    # Test 2 - Approved claims

    result = service.get_claims(
        status="Approved"
    )

    check(
        "Test 2 - Approved claims",
        result.total_claims == 6
        and result.total_claim_amount == 327000
    )


    # Test 3 - Pending claims

    result = service.get_claims(
        status="Pending"
    )

    check(
        "Test 3 - Pending claims",
        result.total_claims == 3
        and result.total_claim_amount == 162000
    )


    # Test 4 - Rejected claims

    result = service.get_claims(
        status="Rejected"
    )

    check(
        "Test 4 - Rejected claims",
        result.total_claims == 3
        and result.total_claim_amount == 68000
    )


    # Test 5 - Patient filter

    result = service.get_claims(
        patient_id="P101"
    )

    check(
        "Test 5 - Patient filter",
        result.total_claims == 2
        and result.total_claim_amount == 70000
    )


    # Test 6 - Policy filter

    result = service.get_claims(
        policy_id="POL205"
    )

    check(
        "Test 6 - Policy filter",
        result.total_claims == 2
        and result.total_claim_amount == 180000
    )


    # Test 7 - Combined filters

    result = service.get_claims(
        status="Approved",
        patient_id="P101"
    )

    check(
        "Test 7 - Combined filters",
        result.total_claims == 1
        and result.total_claim_amount == 25000
    )


    # Test 8 - Pagination

    result = service.get_claims(
        page=1,
        page_size=5
    )

    check(
        "Test 8 - Pagination",
        result.total_claims == 12
        and result.returned_claims == 5
        and result.total_pages == 3
    )


    # Test 9 - Empty results

    result = service.get_claims(
        patient_id="P999"
    )

    check(
        "Test 9 - Empty results",
        result.total_claims == 0
        and result.claims == []
    )


    # Test 10 - Invalid status

    try:

        service.get_claims(
            status="Unknown"
        )

        check(
            "Test 10 - Invalid status",
            False
        )

    except ValueError:

        check(
            "Test 10 - Invalid status",
            True
        )


    # Test 11 - Document listing

    result = service.get_documents()

    check(
        "Test 11 - Document listing",
        result.total_documents == 3
    )


    # Test 12 - Indexed documents

    check(
        "Test 12 - Indexed documents",
        result.total_documents == 3
        and all(
            document.indexed
            for document in result.documents
        )
    )


    # Test 13 - Chatbot integration

    result = service.ask(
        "Show approved claims"
    )

    check(
        "Test 13 - Chatbot integration",
        result.status == "success"
        and "327,000" in result.answer
        and result.metadata["route"] == "database"
    )


    # Test 14 - Unsupported question

    result = service.ask(
        "How do I install Kubernetes?"
    )

    check(
        "Test 14 - Unsupported question",
        result.status == "no_information"
        and result.sources == []
    )


    # Test 15 - Health check

    result = service.get_health()

    print("\nHealth check response:")

    print(
        result.model_dump_json(indent=4)
    )

    check(
        "Test 15 - Health check",
        result.status == "healthy"
    )


    # Final test summary

    total = passed + failed

    print("\n" + "=" * 60)
    print("BACKEND SERVICE TEST SUMMARY")
    print("=" * 60)

    print("Total tests:", total)
    print("Passed tests:", passed)
    print("Failed tests:", failed)

    print(
        f"Test pass rate: "
        f"{passed / total * 100:.2f}%"
    )

    if failed == 0:

        print(
            "\nAll backend service tests "
            "passed successfully!"
        )

    else:

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
