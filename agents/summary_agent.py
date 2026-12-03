
import copy
import json
import re
import time

from agents.base_agent import BaseAgent, AgentResponse


class SummaryAgent(BaseAgent):

    def __init__(self):

        super().__init__("Summary Agent")

        print("\nSummary Agent initialized successfully")

    @staticmethod
    def source_key(source):

        return (
            source.get("source_type", "document"),
            source.get("document"),
            source.get("page"),
            source.get("chunk_id"),
            source.get("path")
        )

    def merge_sources(self, responses):

        merged_sources = []

        source_lookup = {}

        citation_maps = []

        for response in responses:

            citation_map = {}

            if response.status != "success":

                citation_maps.append(citation_map)

                continue

            for position, source in enumerate(
                response.sources,
                start=1
            ):

                source_copy = copy.deepcopy(source)

                old_id = source_copy.get(
                    "source_id",
                    position
                )

                key = self.source_key(source_copy)

                if key not in source_lookup:

                    new_id = len(merged_sources) + 1

                    source_lookup[key] = new_id

                    source_copy["source_id"] = new_id

                    source_copy["agents"] = [
                        response.agent_name
                    ]

                    merged_sources.append(source_copy)

                else:

                    new_id = source_lookup[key]

                    existing = merged_sources[new_id - 1]

                    existing.setdefault("evidence", [])

                    for quote in source_copy.get(
                        "evidence",
                        []
                    ):

                        if quote not in existing["evidence"]:

                            existing["evidence"].append(quote)

                    if response.agent_name not in (
                        existing["agents"]
                    ):

                        existing["agents"].append(
                            response.agent_name
                        )

                citation_map[old_id] = new_id

            citation_maps.append(citation_map)

        return merged_sources, citation_maps

    @staticmethod
    def remap_citations(answer, citation_map):

        def replace_citation(match):

            old_id = int(match.group(1))

            if old_id not in citation_map:

                raise ValueError(
                    f"Unknown citation ID: {old_id}"
                )

            return f"[{citation_map[old_id]}]"

        return re.sub(
            r"\[(\d+)\]",
            replace_citation,
            answer
        )

    def prepare_answer(self, response, citation_map):

        answer = response.answer.strip()

        if not answer:

            raise ValueError(
                "Successful agent returned an empty answer"
            )

        answer = self.remap_citations(
            answer,
            citation_map
        )

        existing_ids = {
            int(number)
            for number in re.findall(
                r"\[(\d+)\]",
                answer
            )
        }

        missing_ids = sorted(
            set(citation_map.values()) - existing_ids
        )

        if missing_ids:

            citations = " ".join(
                f"[{source_id}]"
                for source_id in missing_ids
            )

            answer = f"{answer} {citations}"

        return answer

    def run(
        self,
        question: str,
        responses: list[AgentResponse] | None = None
    ) -> AgentResponse:

        start_time = time.perf_counter()

        question = question.strip()

        if not question:

            return self.error_response(
                question,
                "Question cannot be empty"
            )

        if not responses:

            return self.error_response(
                question,
                "No agent responses provided"
            )

        try:

            if not isinstance(responses, list):

                raise ValueError(
                    "Responses must be a list"
                )

            if not all(
                isinstance(response, AgentResponse)
                for response in responses
            ):

                raise ValueError(
                    "Invalid agent response object"
                )

            valid_statuses = {
                "success",
                "no_information",
                "error",
                "partial_success"
            }

            for response in responses:

                if response.status not in valid_statuses:

                    raise ValueError(
                        f"Unsupported agent status: "
                        f"{response.status}"
                    )

                if (
                    response.status == "success"
                    and not response.sources
                ):

                    raise ValueError(
                        f"{response.agent_name} returned "
                        f"success without sources"
                    )

            successful = [
                response
                for response in responses
                if response.status == "success"
            ]

            unsuccessful = [
                response
                for response in responses
                if response.status != "success"
            ]

            merged_sources, citation_maps = (
                self.merge_sources(responses)
            )

            answer_parts = []

            structured_results = []

            agent_details = []

            for response, citation_map in zip(
                responses,
                citation_maps
            ):

                agent_details.append({
                    "agent_name": response.agent_name,
                    "question": response.question,
                    "status": response.status,
                    "error": response.error
                })

                if response.status == "success":

                    answer = self.prepare_answer(
                        response,
                        citation_map
                    )

                    answer_parts.append(answer)

                    structured_results.append({
                        "agent_name": response.agent_name,
                        "question": response.question,
                        "data": copy.deepcopy(
                            response.data
                        ),
                        "source_ids": sorted(
                            set(citation_map.values())
                        )
                    })

                elif response.status == "no_information":

                    answer_parts.append(
                        f"For '{response.question}': "
                        f"{response.answer}"
                    )

                elif response.status == "partial_success":

                    answer_parts.append(
                        f"For '{response.question}': "
                        f"A complete verified result "
                        f"was not available."
                    )

                else:

                    answer_parts.append(
                        f"For '{response.question}': "
                        f"Unable to retrieve a verified "
                        f"answer from "
                        f"{response.agent_name}."
                    )

            metadata = {
                "agents_used": list(
                    dict.fromkeys(
                        response.agent_name
                        for response in responses
                    )
                ),
                "total_agent_responses": len(responses),
                "successful_responses": len(successful),
                "unsuccessful_responses": len(unsuccessful),
                "total_sources": len(merged_sources),
                "summarization_method":
                    "deterministic_python",
                "llm_used_for_summary": False,
                "agent_details": agent_details,
                "response_time": round(
                    time.perf_counter() - start_time,
                    4
                )
            }

            if not successful:

                if any(
                    response.status == "error"
                    for response in responses
                ):

                    status = "error"

                    answer = (
                        "Unable to generate a verified "
                        "answer from the available agents."
                    )

                    error = (
                        "No successful agent responses"
                    )

                else:

                    status = "no_information"

                    answer = "\n\n".join(answer_parts)

                    error = None

                return AgentResponse(
                    agent_name=self.agent_name,
                    question=question,
                    answer=answer,
                    status=status,
                    sources=[],
                    data=None,
                    metadata=metadata,
                    error=error
                )

            if unsuccessful:

                final_status = "partial_success"

            else:

                final_status = "success"

            final_answer = "\n\n".join(answer_parts)

            return AgentResponse(
                agent_name=self.agent_name,
                question=question,
                answer=final_answer,
                status=final_status,
                sources=merged_sources,
                data={
                    "agent_results": structured_results
                },
                metadata=metadata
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

    print(f"\nAnswer:\n{response.answer}")

    print(f"\nStatus: {response.status}")

    print("\nSources:")

    if response.sources:

        for source in response.sources:

            print(
                f"\n[{source['source_id']}] "
                f"{source.get('document')}"
            )

            if source.get("page") is not None:

                print(f"Page: {source['page']}")

            if source.get("chunk_id"):

                print(
                    f"Chunk ID: {source['chunk_id']}"
                )

            if source.get("path"):

                print(f"Path: {source['path']}")

            for quote in source.get("evidence", []):

                print(f"Evidence: {quote}")

    else:

        print("No sources available.")

    print("\nData:")

    print(
        json.dumps(
            response.data,
            indent=4,
            default=str
        )
    )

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


def create_test_responses():

    database_response = AgentResponse(
        agent_name="Database Agent",
        question="How many rejected claims are there?",
        answer=(
            "There are 3 rejected claims with a total "
            "claim amount of INR 68,000.00."
        ),
        status="success",
        sources=[
            {
                "source_type": "csv",
                "document": "Claims.csv",
                "path": "data/Claims.csv"
            }
        ],
        data={
            "claim_count": 3,
            "total_claim_amount": 68000
        },
        metadata={
            "llm_used": False
        }
    )

    document_response = AgentResponse(
        agent_name="Document Agent",
        question="What is the claim appeal deadline?",
        answer=(
            "30 days of the rejection notification [2]"
        ),
        status="success",
        sources=[
            {
                "source_id": 2,
                "document": "Claim_Guidelines.pdf",
                "page": 1,
                "chunk_id": "CHUNK_0003",
                "similarity_score": 0.6397,
                "evidence": [
                    "Claim Appeal Process Patients can "
                    "request a review of rejected claims "
                    "by submitting supporting documents "
                    "within 30 days of the rejection "
                    "notification."
                ]
            }
        ]
    )

    no_information_response = AgentResponse(
        agent_name="Document Agent",
        question="What is the annual premium?",
        answer=(
            "The requested information is not available "
            "in the provided healthcare documents."
        ),
        status="no_information"
    )

    error_response = AgentResponse(
        agent_name="Document Agent",
        question="What is the appeal deadline?",
        answer="Unable to process the request.",
        status="error",
        error="Simulated Ollama connection failure"
    )

    return (
        database_response,
        document_response,
        no_information_response,
        error_response
    )


def run_tests(agent):

    (
        db_response,
        doc_response,
        no_info_response,
        error_response
    ) = create_test_responses()

    second_db_response = copy.deepcopy(db_response)

    second_db_response.question = (
        "What is the rejected claim amount?"
    )

    second_db_response.answer = (
        "The rejected claim amount is INR 68,000.00."
    )

    invalid_citation_response = copy.deepcopy(
        doc_response
    )

    invalid_citation_response.answer = (
        "The deadline is 30 days [99]"
    )

    original_db = copy.deepcopy(db_response.to_dict())

    original_doc = copy.deepcopy(doc_response.to_dict())

    test_cases = [
        {
            "name": "Database response only",
            "question": "How many claims were rejected?",
            "responses": [db_response],
            "status": "success",
            "check": lambda r:
                "3 rejected claims" in r.answer
                and len(r.sources) == 1
                and "[1]" in r.answer
        },
        {
            "name": "Document response only",
            "question": "What is the appeal deadline?",
            "responses": [doc_response],
            "status": "success",
            "check": lambda r:
                "30 days" in r.answer
                and "[1]" in r.answer
                and "[2]" not in r.answer
        },
        {
            "name": "Combined agent responses",
            "question": (
                "How many claims were rejected and "
                "what is the appeal deadline?"
            ),
            "responses": [db_response, doc_response],
            "status": "success",
            "check": lambda r:
                "3 rejected claims" in r.answer
                and "68,000" in r.answer
                and "30 days" in r.answer
                and len(r.sources) == 2
        },
        {
            "name": "Citation remapping",
            "question": "Combine document and claim details",
            "responses": [doc_response, db_response],
            "status": "success",
            "check": lambda r:
                "notification [1]" in r.answer
                and "68,000.00. [2]" in r.answer
                and r.sources[0]["document"]
                    == "Claim_Guidelines.pdf"
                and r.sources[1]["document"]
                    == "Claims.csv"
        },
        {
            "name": "Duplicate source removal",
            "question": "Summarize rejected claims",
            "responses": [
                db_response,
                second_db_response
            ],
            "status": "success",
            "check": lambda r:
                len(r.sources) == 1
                and r.answer.count("[1]") == 2
        },
        {
            "name": "Partial information handling",
            "question": (
                "Show rejected claims and annual premium"
            ),
            "responses": [
                db_response,
                no_info_response
            ],
            "status": "partial_success",
            "check": lambda r:
                "3 rejected claims" in r.answer
                and "not available" in r.answer
                and len(r.sources) == 1
        },
        {
            "name": "Partial agent failure",
            "question": (
                "Show rejected claims and appeal deadline"
            ),
            "responses": [
                db_response,
                error_response
            ],
            "status": "partial_success",
            "check": lambda r:
                "3 rejected claims" in r.answer
                and "Unable to retrieve" in r.answer
                and len(r.sources) == 1
        },
        {
            "name": "No information handling",
            "question": "What is the annual premium?",
            "responses": [no_info_response],
            "status": "no_information",
            "check": lambda r:
                not r.sources
                and r.data is None
        },
        {
            "name": "Complete agent failure",
            "question": "What is the appeal deadline?",
            "responses": [error_response],
            "status": "error",
            "check": lambda r:
                not r.sources
                and r.error is not None
        },
        {
            "name": "Empty response list",
            "question": "Show claim details",
            "responses": [],
            "status": "error",
            "check": lambda r:
                r.error == "No agent responses provided"
        },
        {
            "name": "Empty question handling",
            "question": "",
            "responses": [db_response],
            "status": "error",
            "check": lambda r:
                r.error == "Question cannot be empty"
        },
        {
            "name": "Structured data preservation",
            "question": "Summarize rejected claims",
            "responses": [db_response, doc_response],
            "status": "success",
            "check": lambda r:
                r.data["agent_results"][0]["data"][
                    "claim_count"
                ] == 3
                and r.data["agent_results"][0]["data"][
                    "total_claim_amount"
                ] == 68000
        },
        {
            "name": "Invalid citation handling",
            "question": "What is the appeal deadline?",
            "responses": [invalid_citation_response],
            "status": "error",
            "check": lambda r:
                "Unknown citation ID" in r.error
                and not r.sources
        },
        {
            "name": "Original response preservation",
            "question": "Combine agent responses",
            "responses": [db_response, doc_response],
            "status": "success",
            "check": lambda r:
                db_response.to_dict() == original_db
                and doc_response.to_dict() == original_doc
        }
    ]

    passed = 0

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        print(
            f"\nRunning Summary Agent test "
            f"{number}/{len(test_cases)}..."
        )

        print(f"Test name: {test['name']}")

        try:

            response = agent.run(
                test["question"],
                test["responses"]
            )

            display_agent_response(response)

            success = (
                response.status == test["status"]
                and test["check"](response)
            )

            if response.status in [
                "success",
                "partial_success"
            ]:

                success = (
                    success
                    and bool(response.sources)
                    and response.metadata.get(
                        "llm_used_for_summary"
                    ) is False
                )

            if success:

                passed += 1

                print("TEST RESULT: PASSED")

            else:

                print("TEST RESULT: REVIEW REQUIRED")

        except Exception as error:

            print(f"TEST ERROR: {error}")

    print("\n" + "=" * 70)

    print("SUMMARY AGENT TEST SUMMARY")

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
            "All Summary Agent tests "
            "passed successfully!"
        )

    else:

        print(
            "Some Summary Agent tests "
            "require further review."
        )


if __name__ == "__main__":

    agent = SummaryAgent()

    run_tests(agent)
