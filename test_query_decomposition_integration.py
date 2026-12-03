
import time
import re

from agents.supervisor_agent import (
    SupervisorAgent,
    MockDocumentAgent
)

from agents.summary_agent import display_agent_response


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


def run_tests():

    start_time = time.perf_counter()

    document_agent = MockDocumentAgent()

    supervisor = SupervisorAgent(
        document_agent=document_agent
    )

    test_cases = [
        {
            "name": "Multiple claim statuses",
            "question": (
                "Show approved and rejected claims"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "6 approved claims",
                "3 rejected claims"
            ],
            "subquestions": 2,
            "document_calls": 0
        },
        {
            "name": "Three claim statuses",
            "question": (
                "Show approved, pending and rejected claims"
            ),
            "route": "database",
            "status": "success",
            "keywords": [
                "6 approved claims",
                "3 pending claims",
                "3 rejected claims"
            ],
            "subquestions": 3,
            "document_calls": 0
        },
        {
            "name": "Multiple patient IDs",
            "question": (
                "Show patient P101 and P105"
            ),
            "route": "database",
            "status": "success",
            "keywords": ["P101", "P105"],
            "subquestions": 2,
            "document_calls": 0
        },
        {
            "name": "Multiple claim IDs",
            "question": (
                "Show claim C301 and C304"
            ),
            "route": "database",
            "status": "success",
            "keywords": ["C301", "C304"],
            "subquestions": 2,
            "document_calls": 0
        },
        {
            "name": "Multiple policy IDs",
            "question": (
                "Show policy POL201 and POL204"
            ),
            "route": "database",
            "status": "success",
            "keywords": ["POL201", "POL204"],
            "subquestions": 2,
            "document_calls": 0
        },
        {
            "name": "Appeal reference resolution",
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
            "subquestions": 2,
            "document_calls": 1
        },
        {
            "name": "Three-part compound question",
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
            "subquestions": 3,
            "document_calls": 1
        },
        {
            "name": "Unsupported date filter",
            "question": (
                "Show approved claims in March"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": ["date filters"],
            "subquestions": 1,
            "document_calls": 0
        },
        {
            "name": "Unsupported amount filter",
            "question": (
                "Show claims above 50000"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": ["numerical filters"],
            "subquestions": 1,
            "document_calls": 0
        },
        {
            "name": "Unsupported status ranking",
            "question": (
                "Show highest rejected claim"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": ["ranking"],
            "subquestions": 1,
            "document_calls": 0
        },
        {
            "name": "Unsupported ID and status filter",
            "question": (
                "Show approved claims for patient P101"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": ["claim-status"],
            "subquestions": 1,
            "document_calls": 0
        },
        {
            "name": "Duplicate question removal",
            "question": (
                "Show approved claims "
                "and show approved claims"
            ),
            "route": "database",
            "status": "success",
            "keywords": ["6 approved claims"],
            "subquestions": 1,
            "document_calls": 0
        },
        {
            "name": "Partial supported question",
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
            "subquestions": 2,
            "document_calls": 1
        },
        {
            "name": "Unsupported patient comparison",
            "question": (
                "Compare patient P101 and P105"
            ),
            "route": "unsupported",
            "status": "no_information",
            "keywords": ["multiple IDs"],
            "subquestions": 1,
            "document_calls": 0
        },
        {
            "name": "Monthly trends regression",
            "question": (
                "Show monthly claim trends"
            ),
            "route": "database",
            "status": "success",
            "keywords": ["month"],
            "subquestions": 1,
            "document_calls": 0
        }
    ]

    passed = 0

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        print("\n" + "=" * 70)

        print(
            f"TEST {number}/{len(test_cases)}"
        )

        print(f"Test name: {test['name']}")

        print("=" * 70)

        before = document_agent.call_count

        try:

            response = supervisor.run(
                test["question"]
            )

            after = document_agent.call_count

            display_agent_response(response)

            answer = response.answer.lower()

            route_plan = response.metadata.get(
                "route_plan",
                []
            )

            checks = {
                "Correct route": (
                    response.metadata.get("route")
                    == test["route"]
                ),
                "Correct status": (
                    response.status
                    == test["status"]
                ),
                "Expected answer": all(
                    keyword.lower() in answer
                    for keyword in test["keywords"]
                ),
                "Correct decomposition count": (
                    len(route_plan)
                    == test["subquestions"]
                ),
                "Correct document calls": (
                    after - before
                    == test["document_calls"]
                ),
                "Citation consistency": (
                    validate_citations(response)
                )
            }

            if test["route"] == "unsupported":

                checks["No unsupported sources"] = (
                    not response.sources
                )

                checks["No agents executed"] = (
                    response.metadata.get(
                        "agents_used"
                    ) == []
                )

            if test["status"] == "partial_success":

                checks["Supported result preserved"] = (
                    bool(response.sources)
                )

            if test["name"] == "Duplicate question removal":

                checks["No duplicate execution"] = (
                    len(
                        response.metadata.get(
                            "execution_details",
                            []
                        )
                    ) == 1
                )

            print("\nValidation checks:")

            for name, result in checks.items():

                print(
                    f"{name}: "
                    f"{'PASSED' if result else 'FAILED'}"
                )

            if all(checks.values()):

                passed += 1

                print("\nTEST RESULT: PASSED")

            else:

                print("\nTEST RESULT: FAILED")

        except Exception as error:

            print(f"TEST ERROR: {error}")

    total = len(test_cases)

    print("\n" + "=" * 70)

    print("QUERY DECOMPOSITION INTEGRATION TEST SUMMARY")

    print("=" * 70)

    print(f"Total tests: {total}")

    print(f"Passed tests: {passed}")

    print(f"Failed tests: {total - passed}")

    print(
        f"Test pass rate: "
        f"{passed / total * 100:.2f}%"
    )

    print(
        f"Total execution time: "
        f"{time.perf_counter() - start_time:.2f} seconds"
    )

    if passed == total:

        print(
            "All query decomposition integration "
            "tests passed successfully!"
        )

    else:

        print(
            "Some integration tests require "
            "further review."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
