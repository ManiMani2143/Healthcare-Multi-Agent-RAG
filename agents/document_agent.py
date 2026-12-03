
import json
import time

from agents.base_agent import BaseAgent, AgentResponse
from rag.rag_pipeline import RAGPipeline


class DocumentAgent(BaseAgent):

    def __init__(self, pipeline=None):

        super().__init__("Document Agent")

        print("\nInitializing Document Agent...")

        self.pipeline = (
            pipeline
            if pipeline is not None
            else RAGPipeline()
        )

        print("Document Agent initialized successfully")

    def run(self, question: str) -> AgentResponse:

        start_time = time.perf_counter()

        question = question.strip()

        if not question:

            return self.error_response(
                question,
                "Question cannot be empty"
            )

        try:

            result = self.pipeline.ask(question)

            metadata = {
                "model": result.get("model"),
                "retrieved_chunks": result.get(
                    "retrieved_chunks", 0
                ),
                "highest_similarity": result.get(
                    "highest_similarity"
                ),
                "llm_response_time": result.get(
                    "llm_response_time", 0
                ),
                "total_response_time": round(
                    time.perf_counter() - start_time,
                    2
                ),
                "generated_tokens": result.get(
                    "generated_tokens", 0
                ),
                "retry_count": result.get(
                    "retry_count", 0
                ),
                "rag_status": result.get("status")
            }

            if (
                result["status"] == "success"
                and result.get("sources")
            ):

                return self.success_response(
                    question=question,
                    answer=result["answer"],
                    sources=result["sources"],
                    metadata=metadata
                )

            if result["status"] in [
                "no_relevant_context",
                "insufficient_context"
            ]:

                return AgentResponse(
                    agent_name=self.agent_name,
                    question=question,
                    answer=result["answer"],
                    status="no_information",
                    sources=[],
                    metadata=metadata
                )

            return AgentResponse(
                agent_name=self.agent_name,
                question=question,
                answer=(
                    "Unable to generate a verified "
                    "answer from the documents."
                ),
                status="error",
                sources=[],
                metadata=metadata,
                error=result.get(
                    "status",
                    "Unknown RAG error"
                )
            )

        except Exception as error:

            return self.error_response(
                question,
                error
            )


def display_agent_response(response):

    print("\n" + "=" * 70)

    print(f"AGENT: {response.agent_name}")

    print("=" * 70)

    print(f"Question: {response.question}")

    print(f"\nAnswer: {response.answer}")

    print(f"\nStatus: {response.status}")

    print("\nSources:")

    if response.sources:

        for source in response.sources:

            print(
                f"\nDocument: "
                f"{source['document']}"
            )

            print(
                f"Page: {source['page']}"
            )

            print(
                f"Chunk ID: {source['chunk_id']}"
            )

            print(
                f"Similarity: "
                f"{source['similarity_score']}"
            )

            for evidence in source.get(
                "evidence", []
            ):

                print(f"Evidence: {evidence}")

    else:

        print("No sources available.")

    print("\nMetadata:")

    print(
        json.dumps(
            response.metadata,
            indent=4
        )
    )

    if response.error:

        print(f"\nError: {response.error}")

    print("=" * 70)


def run_tests(agent):

    test_cases = [
        {
            "question": (
                "What documents are required "
                "for insurance claims?"
            ),
            "expected_status": "success",
            "expected_keywords": [
                "claim form",
                "insurance policy details",
                "hospital bills",
                "medical reports",
                "discharge summary"
            ]
        },
        {
            "question": (
                "What is the waiting period "
                "for pre-existing conditions?"
            ),
            "expected_status": "success",
            "expected_keywords": [
                "24 months"
            ]
        },
        {
            "question": (
                "What is the deadline for appealing "
                "a rejected insurance claim?"
            ),
            "expected_status": "success",
            "expected_keywords": [
                "30 days"
            ]
        },
        {
            "question": (
                "What is the annual premium amount "
                "for the insurance policy?"
            ),
            "expected_status": "no_information",
            "expected_keywords": []
        },
        {
            "question": "How do I install Kubernetes?",
            "expected_status": "no_information",
            "expected_keywords": []
        },
        {
            "question": "",
            "expected_status": "error",
            "expected_keywords": []
        }
    ]

    passed = 0

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        print(
            f"\nRunning Document Agent test "
            f"{number}/{len(test_cases)}..."
        )

        response = agent.run(
            test["question"]
        )

        display_agent_response(response)

        answer = response.answer.lower()

        evidence_text = " ".join(
            quote
            for source in response.sources
            for quote in source.get("evidence", [])
        ).lower()

        success = (
            response.status
            == test["expected_status"]
        )

        if test["expected_status"] == "success":

            success = (
                success
                and bool(response.sources)
                and all(
                    keyword.lower() in answer
                    for keyword
                    in test["expected_keywords"]
                )
                and all(
                    keyword.lower() in evidence_text
                    for keyword
                    in test["expected_keywords"]
                )
            )

        else:

            success = (
                success
                and not response.sources
            )

        if success:

            passed += 1

            print("TEST RESULT: PASSED")

        else:

            print("TEST RESULT: REVIEW REQUIRED")

    print("\n" + "=" * 70)

    print("DOCUMENT AGENT TEST SUMMARY")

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

    if passed == len(test_cases):

        print(
            "All Document Agent tests "
            "passed successfully!"
        )

    else:

        print(
            "Some Document Agent tests "
            "require further review."
        )


if __name__ == "__main__":

    agent = DocumentAgent()

    run_tests(agent)
