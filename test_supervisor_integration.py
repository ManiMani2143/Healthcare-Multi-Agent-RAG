
import time
import re

from agents.supervisor_agent import SupervisorAgent
from agents.summary_agent import display_agent_response


def validate_citations(response):

    citation_ids = {
        int(number)
        for number in re.findall(
            r"\[(\d+)\]",
            response.answer
        )
    }

    source_ids = {
        source["source_id"]
        for source in response.sources
    }

    return citation_ids == source_ids


def run_tests():

    start_time = time.perf_counter()

    print("\n" + "=" * 70)
    print("LIVE SUPERVISOR AGENT TESTING")
    print("=" * 70)

    # Initialize actual agents.
    # No mock agents are used.

    supervisor = SupervisorAgent()

    test_cases = [
        {
            "name": "Database-only question",
            "question": (
                "How many approved claims are there?"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "6 approved claims",
                "327,000"
            ],
            "sources": ["Claims.csv"]
        },
        {
            "name": "Document-only question",
            "question": (
                "What is the waiting period "
                "for pre-existing conditions?"
            ),
            "route": "document",
            "status": "success",
            "keywords": ["24 months"],
            "sources": ["Insurance_Policy.pdf"]
        },
        {
            "name": "Combined database and document question",
            "question": (
                "How many claims were rejected, "
                "and what is the appeal deadline?"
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
            ]
        },
        {
            "name": "Missing information",
            "question": (
                "What is the annual premium?"
            ),
            "route": "document",
            "status": "no_information",
            "keywords": ["not available"],
            "sources": []
        },
        {
            "name": "Partial information",
            "question": (
                "Show rejected claims and "
                "what is the annual premium?"
            ),
            "route": "both",
            "status": "partial_success",
            "keywords": [
                "3 rejected claims",
                "68,000",
                "not available"
            ],
            "sources": ["Claims.csv"]
        },
        {
            "name": "Unsupported question",
            "question": (
                "How do I install Kubernetes?"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": ["healthcare"],
            "sources": []
        },
        {
            "name": "Unknown patient",
            "question": "Show patient P999",
            "route": "database",
            "status": "no_information",
            "keywords": ["not found"],
            "sources": []
        }
    ]

    passed = 0

    results = []

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        test_start = time.perf_counter()

        print("\n" + "=" * 70)

        print(
            f"LIVE TEST {number}/{len(test_cases)}"
        )

        print(f"Test name: {test['name']}")

        print("=" * 70)

        try:

            response = supervisor.run(
                test["question"]
            )

            display_agent_response(response)

            answer = response.answer.lower()

            actual_sources = {
                source.get("document")
                for source in response.sources
            }

            actual_route = response.metadata.get(
                "route"
            )

            checks = {
                "Correct route":
                    actual_route == test["route"],

                "Correct response status":
                    response.status == test["status"],

                "Expected answer facts":
                    all(
                        keyword.lower() in answer
                        for keyword in test["keywords"]
                    ),

                "Required sources":
                    set(test["sources"]).issubset(
                        actual_sources
                    ),

                "Citation consistency":
                    validate_citations(response)
            }

            if not test["sources"]:

                checks["No unsupported sources"] = (
                    not response.sources
                )

            if test["route"] == "both":

                checks["Both agents executed"] = (
                    set(
                        response.metadata.get(
                            "agents_used",
                            []
                        )
                    ) == {
                        "Database Agent",
                        "Document Agent"
                    }
                )

            if number == 1:

                checks["Lazy document initialization"] = (
                    supervisor.document_agent is None
                )

            if number == 2:

                evidence = " ".join(
                    quote
                    for source in response.sources
                    for quote in source.get(
                        "evidence",
                        []
                    )
                ).lower()

                checks["Waiting period evidence"] = (
                    "24 months" in evidence
                )

            if number == 3:

                evidence = " ".join(
                    quote
                    for source in response.sources
                    for quote in source.get(
                        "evidence",
                        []
                    )
                ).lower()

                checks["Appeal deadline evidence"] = (
                    "30 days" in evidence
                    and "rejection notification"
                    in evidence
                )

                agent_results = (
                    response.data or {}
                ).get("agent_results", [])

                database_results = [
                    item["data"]
                    for item in agent_results
                    if item["agent_name"]
                    == "Database Agent"
                ]

                checks["Structured claim data"] = (
                    bool(database_results)
                    and database_results[0].get(
                        "claim_count"
                    ) == 3
                    and database_results[0].get(
                        "total_claim_amount"
                    ) == 68000
                )

            if test["route"] == "unsupported":

                checks["No agents executed"] = (
                    response.metadata.get(
                        "agents_used"
                    ) == []
                )

            print("\nValidation checks:")

            for name, result in checks.items():

                status = (
                    "PASSED" if result else "FAILED"
                )

                print(f"{name}: {status}")

            success = all(checks.values())

        except Exception as error:

            success = False

            print(f"TEST ERROR: {error}")

        elapsed = round(
            time.perf_counter() - test_start,
            2
        )

        if success:

            passed += 1

            print("\nTEST RESULT: PASSED")

        else:

            print("\nTEST RESULT: REVIEW REQUIRED")

        print(f"Execution time: {elapsed} seconds")

        results.append({
            "name": test["name"],
            "passed": success,
            "time": elapsed
        })

    print("\n" + "=" * 70)
    print("LIVE SUPERVISOR TEST RESULTS")
    print("=" * 70)

    for result in results:

        status = (
            "PASSED"
            if result["passed"]
            else "FAILED"
        )

        print(
            f"{result['name']}: "
            f"{status} "
            f"({result['time']} seconds)"
        )

    print("\n" + "=" * 70)
    print("LIVE SUPERVISOR TEST SUMMARY")
    print("=" * 70)

    print(f"Total tests: {len(test_cases)}")
    print(f"Passed tests: {passed}")

    print(
        f"Failed tests: "
        f"{len(test_cases) - passed}"
    )

    print(
        f"Test pass rate: "
        f"{passed / len(test_cases) * 100:.2f}%"
    )

    print(
        f"Total execution time: "
        f"{time.perf_counter() - start_time:.2f} "
        f"seconds"
    )

    if passed == len(test_cases):

        print(
            "\nAll live Supervisor Agent tests "
            "passed successfully!"
        )

    else:

        print(
            "\nSome live tests require "
            "further review."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
