
import time

import httpx

from frontend.config import (
    API_BASE_URL,
    API_TIMEOUT,
    HEALTH_TIMEOUT,
    ASK_ENDPOINT,
    CLAIMS_ENDPOINT,
    DOCUMENTS_ENDPOINT,
    HEALTH_ENDPOINT,
    MAX_QUESTION_LENGTH,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    CLAIM_STATUSES
)


class HealthcareAPIClient:

    def __init__(
        self,
        base_url=API_BASE_URL,
        timeout=API_TIMEOUT
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @staticmethod
    def error_response(
        message,
        error_type,
        status_code=None
    ):
        return {
            "status": "error",
            "message": message,
            "error_type": error_type,
            "status_code": status_code
        }

    def _request(
        self,
        method,
        endpoint,
        params=None,
        payload=None,
        timeout=None
    ):
        url = f"{self.base_url}{endpoint}"

        request_timeout = (
            self.timeout
            if timeout is None
            else timeout
        )

        try:
            with httpx.Client(
                timeout=request_timeout
            ) as client:

                response = client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=payload
                )

            # Preserve structured health information
            # when the backend reports unhealthy status.
            if (
                endpoint == HEALTH_ENDPOINT
                and response.status_code == 503
            ):
                data = response.json()

                if (
                    isinstance(data, dict)
                    and data.get("status") == "unhealthy"
                ):
                    return data

            if response.status_code == 422:
                return self.error_response(
                    "Invalid request. Please check your input.",
                    "validation_error",
                    422
                )

            if response.status_code >= 500:
                return self.error_response(
                    "The backend could not process "
                    "your request. Please try again.",
                    "server_error",
                    response.status_code
                )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                return self.error_response(
                    "Unexpected response from the backend.",
                    "invalid_response"
                )

            return data

        except httpx.TimeoutException:
            return self.error_response(
                "The request timed out. "
                "The local AI model may be busy. "
                "Please try again.",
                "timeout"
            )

        except httpx.ConnectError:
            return self.error_response(
                "Unable to connect to the backend. "
                "Please verify that FastAPI is running.",
                "connection_error"
            )

        except httpx.HTTPStatusError as exc:
            return self.error_response(
                "The API request was unsuccessful.",
                "http_error",
                exc.response.status_code
            )

        except httpx.RequestError:
            return self.error_response(
                "A network error occurred. "
                "Please try again.",
                "network_error"
            )

        except ValueError:
            return self.error_response(
                "The backend returned an invalid response.",
                "invalid_response"
            )

    def ask(self, question):

        if not isinstance(question, str):
            return self.error_response(
                "Question must be a string.",
                "validation_error"
            )

        question = question.strip()

        if not question:
            return self.error_response(
                "Please enter a question.",
                "validation_error"
            )

        if len(question) > MAX_QUESTION_LENGTH:
            return self.error_response(
                f"Question must not exceed "
                f"{MAX_QUESTION_LENGTH} characters.",
                "validation_error"
            )

        return self._request(
            method="POST",
            endpoint=ASK_ENDPOINT,
            payload={"question": question}
        )

    def get_claims(
        self,
        status=None,
        patient_id=None,
        policy_id=None,
        page=1,
        page_size=DEFAULT_PAGE_SIZE
    ):

        if (
            type(page) is not int
            or type(page_size) is not int
            or page < 1
            or page_size < 1
            or page_size > MAX_PAGE_SIZE
        ):
            return self.error_response(
                "Invalid pagination parameters.",
                "validation_error"
            )

        params = {
            "page": page,
            "page_size": page_size
        }

        if status is not None:
            if not isinstance(status, str):
                return self.error_response(
                    "Invalid claim status.",
                    "validation_error"
                )

            status = status.strip().title()

            if status not in CLAIM_STATUSES:
                return self.error_response(
                    "Invalid claim status.",
                    "validation_error"
                )

            if status != "All":
                params["status"] = status

        for key, value in [
            ("patient_id", patient_id),
            ("policy_id", policy_id)
        ]:
            if value is not None:
                if not isinstance(value, str):
                    return self.error_response(
                        f"Invalid {key}.",
                        "validation_error"
                    )

                value = value.strip().upper()

                if value:
                    params[key] = value

        return self._request(
            method="GET",
            endpoint=CLAIMS_ENDPOINT,
            params=params
        )

    def get_documents(self):

        return self._request(
            method="GET",
            endpoint=DOCUMENTS_ENDPOINT
        )

    def get_health(self):

        return self._request(
            method="GET",
            endpoint=HEALTH_ENDPOINT,
            timeout=HEALTH_TIMEOUT
        )


def run_api_client_tests():

    client = HealthcareAPIClient()

    passed = 0
    failed = 0

    def check(name, condition):
        nonlocal passed, failed

        if condition:
            passed += 1
            print(f"[PASS] {name}")
        else:
            failed += 1
            print(f"[FAIL] {name}")

    start_time = time.perf_counter()

    print("=" * 65)
    print("FRONTEND API CLIENT TESTING")
    print("=" * 65)

    print(f"Backend URL: {client.base_url}\n")

    # Test 1: Health endpoint
    health = client.get_health()

    check(
        "Backend health",
        health.get("status") == "healthy"
    )

    # Test 2: All claims
    claims = client.get_claims()

    check(
        "Retrieve all claims",
        claims.get("total_claims") == 12
        and claims.get("total_claim_amount") == 557000
    )

    # Test 3: Approved claims
    approved = client.get_claims(
        status="Approved"
    )

    check(
        "Approved claims filter",
        approved.get("total_claims") == 6
        and approved.get("total_claim_amount") == 327000
    )

    # Test 4: Pending claims
    pending = client.get_claims(
        status="Pending"
    )

    check(
        "Pending claims filter",
        pending.get("total_claims") == 3
        and pending.get("total_claim_amount") == 162000
    )

    # Test 5: Rejected claims
    rejected = client.get_claims(
        status="Rejected"
    )

    check(
        "Rejected claims filter",
        rejected.get("total_claims") == 3
        and rejected.get("total_claim_amount") == 68000
    )

    # Test 6: Patient filter
    patient = client.get_claims(
        patient_id="P101"
    )

    check(
        "Patient filter",
        patient.get("total_claims") == 2
        and patient.get("total_claim_amount") == 70000
    )

    # Test 7: Policy filter
    policy = client.get_claims(
        policy_id="POL205"
    )

    check(
        "Policy filter",
        policy.get("total_claims") == 2
        and policy.get("total_claim_amount") == 180000
    )

    # Test 8: Pagination
    pagination = client.get_claims(
        page=1,
        page_size=5
    )

    check(
        "Claims pagination",
        pagination.get("returned_claims") == 5
        and pagination.get("total_pages") == 3
    )

    # Test 9: Documents
    documents = client.get_documents()

    check(
        "Retrieve indexed documents",
        documents.get("total_documents") == 3
        and len(documents.get("documents", [])) == 3
        and all(
            document.get("indexed")
            for document in documents.get("documents", [])
        )
    )

    # Test 10: Database chatbot
    answer = client.ask(
        "Show approved claims"
    )

    check(
        "Database chatbot request",
        answer.get("status") == "success"
        and "327000" in answer.get(
            "answer", ""
        ).replace(",", "")
    )

    # Test 11: Unsupported question
    unsupported = client.ask(
        "How do I install Kubernetes?"
    )

    check(
        "Unsupported question handling",
        unsupported.get("status") == "no_information"
    )

    # Test 12: Empty question
    empty = client.ask("")

    check(
        "Empty question validation",
        empty.get("error_type") == "validation_error"
    )

    # Test 13: Invalid claim status
    invalid_status = client.get_claims(
        status="Unknown"
    )

    check(
        "Invalid claim status validation",
        invalid_status.get("error_type")
        == "validation_error"
    )

    # Test 14: Invalid pagination
    invalid_page = client.get_claims(
        page=0
    )

    check(
        "Invalid pagination validation",
        invalid_page.get("error_type")
        == "validation_error"
    )

    # Test 15: Backend unavailable
    unavailable_client = HealthcareAPIClient(
        base_url="http://127.0.0.1:65534",
        timeout=2.0
    )

    unavailable = unavailable_client.get_health()

    check(
        "Backend connection failure handling",
        unavailable.get("status") == "error"
        and unavailable.get("error_type")
        == "connection_error"
    )

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 65)
    print("FRONTEND API CLIENT TEST SUMMARY")
    print("=" * 65)

    print(f"Total tests : {passed + failed}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")
    print(f"Time taken  : {elapsed:.2f} seconds")

    if failed == 0:
        print("\nALL FRONTEND API CLIENT TESTS PASSED")
    else:
        print("\nSOME TESTS FAILED")

    return failed == 0


if __name__ == "__main__":
    success = run_api_client_tests()

    raise SystemExit(0 if success else 1)
