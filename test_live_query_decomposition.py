
import re
import time
import json

from pathlib import Path

from agents.supervisor_agent import SupervisorAgent
from agents.summary_agent import display_agent_response


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

REPORT_PATH = (
    REPORT_DIR / "live_query_decomposition_report.json"
)


def validate_citations(response):

    answer_ids = {
        int(value)
        for value in re.findall(
            r"\[(\d+)\]",
            response.answer
        )
    }

    source_ids = {
        source["source_id"]
        for source in response.sources
    }

    return answer_ids == source_ids


def validate_document_evidence(response):

    document_sources = [
        source
        for source in response.sources
        if source.get("document", "").lower().endswith(
            (".pdf", ".txt")
        )
    ]

    for source in document_sources:

        evidence = source.get("evidence", [])

        if not isinstance(evidence, list):

            return False

        if not evidence:

            return False

        if not all(
            isinstance(quote, str) and quote.strip()
            for quote in evidence
        ):

            return False

    return True


def get_source_names(response):

    return {
        source.get("document", "")
        for source in response.sources
    }


def get_document_evidence(response):

    evidence = []

    for source in response.sources:

        if source.get("document", "").lower().endswith(
            (".pdf", ".txt")
        ):

            evidence.extend(
                source.get("evidence", [])
            )

    return " ".join(evidence).lower()


def get_test_cases():

    return [
        {
            "name": "Multiple claim statuses",
            "question": (
                "Show approved and rejected claims"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "6 approved claims",
                "327,000",
                "3 rejected claims",
                "68,000"
            ],
            "sources": [
                "Claims.csv"
            ],
            "subquestions": 2,
            "evidence_keywords": [],
            "document_calls": 0
        },
        {
            "name": "Multiple patient IDs",
            "question": (
                "Show patient P101 and P105"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "P101",
                "P105",
                "70,000",
                "180,000"
            ],
            "sources": [
                "Patients.csv",
                "Claims.csv",
                "Insurance_Policies.csv"
            ],
            "subquestions": 2,
            "evidence_keywords": [],
            "document_calls": 0
        },
        {
            "name": "Multiple claim IDs",
            "question": (
                "Show claim C301 and C304"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "C301",
                "C304",
                "25,000",
                "15,000",
                "approved",
                "rejected"
            ],
            "sources": [
                "Claims.csv"
            ],
            "subquestions": 2,
            "evidence_keywords": [],
            "document_calls": 0
        },
        {
            "name": "Live appeal reference resolution",
            "question": (
                "Show rejected claims "
                "and their appeal deadline"
            ),
            "route": "both",
            "status": "success",
            "keywords": [
                "3 rejected claims",
                "68,000",
                "30 days"
            ],
            "sources": [
                "Claims.csv",
                "Claim_Guidelines.pdf"
            ],
            "subquestions": 2,
            "evidence_keywords": [
                "30 days",
                "rejection"
            ],
            "document_calls": 1
        },
        {
            "name": "Three-part live compound question",
            "question": (
                "Show approved and rejected claims "
                "and what is the appeal deadline?"
            ),
            "route": "both",
            "status": "success",
            "keywords": [
                "6 approved claims",
                "3 rejected claims",
                "30 days"
            ],
            "sources": [
                "Claims.csv",
                "Claim_Guidelines.pdf"
            ],
            "subquestions": 3,
            "evidence_keywords": [
                "30 days",
                "rejection"
            ],
            "document_calls": 1
        },
        {
            "name": "Highest claim and document requirements",
            "question": (
                "Show highest claim "
                "and required claim documents"
            ),
            "route": "both",
            "status": "success",
            "keywords": [
                "C306",
                "120,000",
                "claim form",
                "policy details",
                "hospital bills",
                "medical reports",
                "discharge summary"
            ],
            "sources": [
                "Claims.csv"
            ],
            "subquestions": 2,
            "evidence_keywords": [
                "claim form",
                "policy details",
                "hospital bills",
                "medical reports",
                "discharge summary"
            ],
            "document_calls": 1
        },
        {
            "name": "Waiting period and patient information",
            "question": (
                "Show patient P101 and what is the "
                "waiting period for pre-existing conditions?"
            ),
            "route": "both",
            "status": "success",
            "keywords": [
                "P101",
                "70,000",
                "24 months"
            ],
            "sources": [
                "Patients.csv",
                "Insurance_Policy.pdf"
            ],
            "subquestions": 2,
            "evidence_keywords": [
                "24 months",
                "pre-existing"
            ],
            "document_calls": 1
        },
        {
            "name": "Unsupported date filter",
            "question": (
                "Show approved claims in March"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": [
                "date filters"
            ],
            "sources": [],
            "subquestions": 1,
            "evidence_keywords": [],
            "document_calls": 0
        },
        {
            "name": "Partial response with live document answer",
            "question": (
                "Show approved claims in March "
                "and what is the appeal deadline?"
            ),
            "route": "document",
            "status": "partial_success",
            "keywords": [
                "date filters",
                "30 days"
            ],
            "sources": [
                "Claim_Guidelines.pdf"
            ],
            "subquestions": 2,
            "evidence_keywords": [
                "30 days"
            ],
            "document_calls": 1
        },
        {
            "name": "Missing document information",
            "question": (
                "Show rejected claims "
                "and what is the annual premium?"
            ),
            "route": "both",
            "status": "partial_success",
            "keywords": [
                "3 rejected claims",
                "68,000",
                "not available"
            ],
            "sources": [
                "Claims.csv"
            ],
            "subquestions": 2,
            "evidence_keywords": [],
            "document_calls": 1
        },
        {
            "name": "Duplicate question removal",
            "question": (
                "Show approved claims "
                "and show approved claims"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "6 approved claims",
                "327,000"
            ],
            "sources": [
                "Claims.csv"
            ],
            "subquestions": 1,
            "evidence_keywords": [],
            "document_calls": 0
        },
        {
            "name": "Unsupported general question",
            "question": (
                "How do I install Kubernetes?"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": [
                "healthcare"
            ],
            "sources": [],
            "subquestions": 1,
            "evidence_keywords": [],
            "document_calls": 0
        }
    ]


def run_tests():

    overall_start = time.perf_counter()

    print("\n" + "=" * 75)

    print("LIVE MULTI-AGENT INTEGRATION TESTING")

    print("=" * 75)

    # Actual Supervisor Agent.
    # No MockDocumentAgent is supplied.

    supervisor = SupervisorAgent()

    test_cases = get_test_cases()

    passed = 0

    results = []

    response_times = []

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        print("\n" + "=" * 75)

        print(
            f"LIVE TEST {number}/{len(test_cases)}"
        )

        print(f"Test name: {test['name']}")

        print(f"Question: {test['question']}")

        print("=" * 75)

        test_start = time.perf_counter()

        try:

            response = supervisor.run(
                test["question"]
            )

            elapsed = round(
                time.perf_counter() - test_start,
                4
            )

            response_times.append(elapsed)

            display_agent_response(response)

            answer = response.answer.lower()

            source_names = get_source_names(
                response
            )

            evidence_text = get_document_evidence(
                response
            )

            route_plan = response.metadata.get(
                "route_plan",
                []
            )

            execution_details = response.metadata.get(
                "execution_details",
                []
            )

            document_executions = sum(
                item.get("route") == "document"
                for item in execution_details
            )

            checks = {
                "Correct route": (
                    response.metadata.get("route")
                    == test["route"]
                ),

                "Correct response status": (
                    response.status
                    == test["status"]
                ),

                "Expected answer keywords": all(
                    keyword.lower() in answer
                    for keyword in test["keywords"]
                ),

                "Required sources available": (
                    set(test["sources"])
                    .issubset(source_names)
                ),

                "Correct subquestion count": (
                    len(route_plan)
                    == test["subquestions"]
                ),

                "Correct document execution count": (
                    document_executions
                    == test["document_calls"]
                ),

                "Citation consistency": (
                    validate_citations(response)
                ),

                "Document evidence available": (
                    validate_document_evidence(
                        response
                    )
                ),

                "Expected evidence keywords": all(
                    keyword.lower() in evidence_text
                    for keyword
                    in test["evidence_keywords"]
                )
            }

            # Verify document sources for questions
            # requiring a successful document answer.

            if test["evidence_keywords"]:

                checks["Actual document source"] = any(
                    name.lower().endswith(
                        (".pdf", ".txt")
                    )
                    for name in source_names
                )

            # Unsupported questions must not execute
            # the database or document agents.

            if test["route"] == "unsupported":

                checks["No unsupported sources"] = (
                    not response.sources
                )

                checks["No agents executed"] = (
                    response.metadata.get(
                        "agents_used"
                    ) == []
                    and not execution_details
                )

            # Verify supported results are preserved
            # when another subquestion is unsupported.

            if test["status"] == "partial_success":

                checks["Supported results preserved"] = (
                    bool(response.sources)
                )

            # Confirm lazy loading before the first
            # document-related question.

            if number <= 3:

                checks["Document Agent lazy loading"] = (
                    supervisor.document_agent is None
                )

            # Confirm duplicate execution is avoided.

            if test["name"] == "Duplicate question removal":

                checks["No duplicate execution"] = (
                    len(execution_details) == 1
                )

            # Ensure unsupported March filtering
            # does not return all approved claims.

            if test["name"] in {
                "Unsupported date filter",
                "Partial response with live document answer"
            }:

                checks["No unfiltered claim results"] = (
                    "6 approved claims" not in answer
                    and "Claims.csv" not in source_names
                )

            print("\nVALIDATION CHECKS")

            print("-" * 60)

            for name, result in checks.items():

                print(
                    f"{name}: "
                    f"{'PASSED' if result else 'FAILED'}"
                )

            missing_keywords = [
                keyword
                for keyword in test["keywords"]
                if keyword.lower() not in answer
            ]

            missing_evidence = [
                keyword
                for keyword in test["evidence_keywords"]
                if keyword.lower() not in evidence_text
            ]

            if missing_keywords:

                print(
                    "\nMissing answer keywords:",
                    missing_keywords
                )

            if missing_evidence:

                print(
                    "\nMissing evidence keywords:",
                    missing_evidence
                )

            success = all(checks.values())

            if success:

                passed += 1

                print("\nTEST RESULT: PASSED")

            else:

                print("\nTEST RESULT: FAILED")

            print(
                f"Response time: {elapsed:.2f} seconds"
            )

            results.append({
                "test_number": number,
                "test_name": test["name"],
                "question": test["question"],
                "passed": success,
                "response_time": elapsed,
                "checks": checks,
                "missing_answer_keywords": (
                    missing_keywords
                ),
                "missing_evidence_keywords": (
                    missing_evidence
                ),
                "response": response.to_dict()
            })

        except Exception as error:

            elapsed = round(
                time.perf_counter() - test_start,
                4
            )

            response_times.append(elapsed)

            print(f"\nTEST ERROR: {error}")

            results.append({
                "test_number": number,
                "test_name": test["name"],
                "question": test["question"],
                "passed": False,
                "response_time": elapsed,
                "error": str(error)
            })

    total = len(test_cases)

    failed = total - passed

    total_time = round(
        time.perf_counter() - overall_start,
        2
    )

    average_time = round(
        sum(response_times) / len(response_times),
        2
    ) if response_times else 0

    pass_rate = round(
        passed / total * 100,
        2
    )

    # Save a detailed JSON report.

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report = {
        "test_suite": (
            "Live Query Decomposition Integration"
        ),
        "total_tests": total,
        "passed_tests": passed,
        "failed_tests": failed,
        "test_pass_rate": pass_rate,
        "total_execution_time": total_time,
        "average_response_time": average_time,
        "results": results
    }

    with open(
        REPORT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            default=str
        )

    print("\n" + "=" * 75)

    print("LIVE QUERY DECOMPOSITION TEST SUMMARY")

    print("=" * 75)

    print(f"Total tests: {total}")

    print(f"Passed tests: {passed}")

    print(f"Failed tests: {failed}")

    print(f"Test pass rate: {pass_rate:.2f}%")

    print(
        f"Total execution time: "
        f"{total_time:.2f} seconds"
    )

    print(
        f"Average response time: "
        f"{average_time:.2f} seconds"
    )

    print(f"Report saved to: {REPORT_PATH}")

    if failed:

        print("\nFAILED TESTS")

        for result in results:

            if not result["passed"]:

                print(
                    f"Test {result['test_number']}: "
                    f"{result['test_name']}"
                )

        print(
            "\nSome live integration tests "
            "require further review."
        )

        raise SystemExit(1)

    print(
        "\nAll live query decomposition "
        "tests passed successfully!"
    )


if __name__ == "__main__":

    run_tests()
