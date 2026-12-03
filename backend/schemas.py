
from typing import Any, Literal

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    ValidationError
)

from backend.config import MAX_QUESTION_LENGTH


# Chatbot request schema

class AskRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        max_length=MAX_QUESTION_LENGTH,
        description="Healthcare insurance question",
        examples=["Show approved claims"]
    )

    @field_validator("question", mode="before")
    @classmethod
    def validate_question(cls, value):

        if not isinstance(value, str):

            raise ValueError(
                "Question must be a string"
            )

        value = value.strip()

        if not value:

            raise ValueError(
                "Question cannot be empty"
            )

        return value


# Source citation schema

class SourceResponse(BaseModel):

    source_id: int

    document: str

    source_type: str | None = None

    path: str | None = None

    page: int | None = None

    chunk_id: str | None = None

    similarity_score: float | None = None

    evidence: list[str] = Field(
        default_factory=list
    )

    agents: list[str] = Field(
        default_factory=list
    )


# Chatbot response schema

class AskResponse(BaseModel):

    agent_name: str

    question: str

    answer: str

    status: Literal[
        "success",
        "partial_success",
        "no_information",
        "error"
    ]

    sources: list[SourceResponse] = Field(
        default_factory=list
    )

    data: Any = None

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )

    error: str | None = None

    response_time: float = Field(
        ge=0
    )

    timestamp: str


# Individual claim record schema

class ClaimRecord(BaseModel):

    Claim_ID: str

    Patient_ID: str

    Policy_ID: str

    Claim_Amount: float = Field(
        ge=0
    )

    Claim_Status: Literal[
        "Approved",
        "Pending",
        "Rejected"
    ]

    Rejection_Reason: str | None = None

    Claim_Date: str


# Claims endpoint response schema

class ClaimsResponse(BaseModel):

    status: str = "success"

    total_claims: int = Field(
        ge=0
    )

    returned_claims: int = Field(
        ge=0
    )

    total_claim_amount: float = Field(
        ge=0
    )

    page: int = Field(
        ge=1
    )

    page_size: int = Field(
        ge=1
    )

    total_pages: int = Field(
        ge=0
    )

    filters: dict[str, Any] = Field(
        default_factory=dict
    )

    claims: list[ClaimRecord] = Field(
        default_factory=list
    )


# Document information schema

class DocumentRecord(BaseModel):

    filename: str

    file_type: str

    size_bytes: int = Field(
        ge=0
    )

    indexed: bool = False


# Documents endpoint response schema

class DocumentsResponse(BaseModel):

    status: str = "success"

    total_documents: int = Field(
        ge=0
    )

    documents: list[DocumentRecord] = Field(
        default_factory=list
    )


# Health endpoint response schema

class HealthResponse(BaseModel):

    status: Literal[
        "healthy",
        "degraded",
        "unhealthy"
    ]

    application: str

    version: str

    timestamp: str

    components: dict[str, Any] = Field(
        default_factory=dict
    )


# Error response schema

class ErrorResponse(BaseModel):

    status: str = "error"

    message: str

    detail: Any = None


# Schema validation tests

def run_tests():

    print("=" * 60)

    print("PYDANTIC SCHEMA VALIDATION")

    print("=" * 60)

    passed = 0

    failed = 0

    test_cases = [
        {
            "name": "Valid question",
            "question": "Show approved claims",
            "expected_valid": True
        },
        {
            "name": "Empty question",
            "question": "",
            "expected_valid": False
        },
        {
            "name": "Whitespace question",
            "question": "   ",
            "expected_valid": False
        },
        {
            "name": "Question with extra spaces",
            "question": "  Show rejected claims  ",
            "expected_valid": True
        },
        {
            "name": "Question exceeding maximum length",
            "question": "a" * 2001,
            "expected_valid": False
        },
        {
            "name": "Invalid question data type",
            "question": 12345,
            "expected_valid": False
        },
        {
            "name": "Null question",
            "question": None,
            "expected_valid": False
        }
    ]

    for number, case in enumerate(
        test_cases,
        start=1
    ):

        try:

            request = AskRequest(
                question=case["question"]
            )

            actual_valid = True

            assert request.question == (
                request.question.strip()
            )

        except ValidationError:

            actual_valid = False

        success = (
            actual_valid == case["expected_valid"]
        )

        if success:

            passed += 1

            print(
                f"Test {number}: "
                f"{case['name']} - PASSED"
            )

        else:

            failed += 1

            print(
                f"Test {number}: "
                f"{case['name']} - FAILED"
            )

    print("\n" + "=" * 60)

    print("SCHEMA VALIDATION SUMMARY")

    print("=" * 60)

    print("Total tests:", len(test_cases))

    print("Passed tests:", passed)

    print("Failed tests:", failed)

    print(
        f"Test pass rate: "
        f"{passed / len(test_cases) * 100:.2f}%"
    )

    if failed == 0:

        print(
            "\nAll schema validation tests "
            "passed successfully!"
        )

    else:

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
