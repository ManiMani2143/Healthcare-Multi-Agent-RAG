
import time
import re

from agents.database_agent import DatabaseAgent
from agents.document_agent import DocumentAgent
from agents.summary_agent import (
    SummaryAgent,
    display_agent_response
)


def main():

    start_time = time.perf_counter()

    print("\n" + "=" * 70)
    print("LIVE MULTI-AGENT INTEGRATION TEST")
    print("=" * 70)

    # Initialize actual agents

    database_agent = DatabaseAgent()

    document_agent = DocumentAgent()

    summary_agent = SummaryAgent()

    question = (
        "How many claims were rejected, and "
        "what is the deadline for appealing them?"
    )

    database_question = (
        "How many rejected claims are there?"
    )

    document_question = (
        "What is the deadline for appealing "
        "a rejected insurance claim?"
    )

    print("\nOriginal user question:")
    print(question)

    # Execute Database Agent

    print("\nExecuting Database Agent...")

    database_response = database_agent.run(
        database_question
    )

    print("Database status:", database_response.status)
    print("Database answer:", database_response.answer)

    # Execute Document Agent

    print("\nExecuting Document Agent...")

    document_response = document_agent.run(
        document_question
    )

    print("Document status:", document_response.status)
    print("Document answer:", document_response.answer)

    # Combine actual agent responses

    print("\nExecuting Summary Agent...")

    final_response = summary_agent.run(
        question,
        [
            database_response,
            document_response
        ]
    )

    display_agent_response(final_response)

    # Validate structured database facts

    database_data = database_response.data or {}

    evidence_text = " ".join(
        quote
        for source in document_response.sources
        for quote in source.get("evidence", [])
    ).lower()

    final_answer = final_response.answer.lower()

    citation_ids = {
        int(number)
        for number in re.findall(
            r"\[(\d+)\]",
            final_response.answer
        )
    }

    source_ids = {
        source["source_id"]
        for source in final_response.sources
    }

    source_documents = {
        source.get("document")
        for source in final_response.sources
    }

    checks = [
        (
            "Database Agent execution",
            database_response.status == "success"
        ),
        (
            "Document Agent execution",
            document_response.status == "success"
        ),
        (
            "Summary Agent execution",
            final_response.status == "success"
        ),
        (
            "Rejected claim count",
            database_data.get("claim_count") == 3
        ),
        (
            "Rejected claim amount",
            database_data.get(
                "total_claim_amount"
            ) == 68000
        ),
        (
            "Appeal deadline",
            "30 days" in final_answer
        ),
        (
            "Appeal deadline evidence",
            "30 days" in evidence_text
            and "rejection notification" in evidence_text
        ),
        (
            "Database facts preserved",
            "3 rejected claims" in final_answer
            and "68,000" in final_answer
        ),
        (
            "CSV source preserved",
            "Claims.csv" in source_documents
        ),
        (
            "PDF source preserved",
            "Claim_Guidelines.pdf" in source_documents
        ),
        (
            "Citation consistency",
            bool(citation_ids)
            and citation_ids == source_ids
        ),
        (
            "Both agents recorded",
            set(
                final_response.metadata.get(
                    "agents_used",
                    []
                )
            ) == {
                "Database Agent",
                "Document Agent"
            }
        ),
        (
            "No additional LLM summarization",
            final_response.metadata.get(
                "llm_used_for_summary"
            ) is False
        ),
        (
            "Structured results preserved",
            len(
                (final_response.data or {}).get(
                    "agent_results",
                    []
                )
            ) == 2
        )
    ]

    passed = 0

    print("\n" + "=" * 70)
    print("LIVE INTEGRATION VALIDATION")
    print("=" * 70)

    for number, (name, result) in enumerate(
        checks,
        start=1
    ):

        if result:

            passed += 1

            print(f"{number}. {name}: PASSED")

        else:

            print(f"{number}. {name}: FAILED")

    total_time = round(
        time.perf_counter() - start_time,
        2
    )

    print("\n" + "=" * 70)
    print("LIVE INTEGRATION TEST SUMMARY")
    print("=" * 70)

    print(f"Total checks: {len(checks)}")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {len(checks) - passed}")

    print(
        f"Test pass rate: "
        f"{passed / len(checks) * 100:.2f}%"
    )

    print(f"Total execution time: {total_time} seconds")

    if passed == len(checks):

        print(
            "\nAll live multi-agent integration "
            "checks passed successfully!"
        )

    else:

        print(
            "\nSome integration checks "
            "require further review."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    main()
