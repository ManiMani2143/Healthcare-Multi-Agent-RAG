
import re
import time
import json

from agents.base_agent import BaseAgent, AgentResponse
from agents.database_agent import DatabaseAgent
from agents.query_decomposer import QueryDecomposer
from agents.summary_agent import (
    SummaryAgent,
    display_agent_response
)


class SupervisorAgent(BaseAgent):

    MAX_QUESTION_LENGTH = 2000

    DOCUMENT_PATTERNS = [
        r"\bdocuments?\b",
        r"\bpaperwork\b",
        r"\bwaiting period\b",
        r"\bpre-existing\b",
        r"\bpreexisting\b",
        r"\bappeal\w*\b",
        r"\bdeadline\b",
        r"\bprocessing time\b",
        r"\bhow long\b",
        r"\bhow many days\b",
        r"\bhow many months\b",
        r"\bcoverage rules\b",
        r"\bwhat is covered\b",
        r"\bwhat does .+ cover\b",
        r"\bexclusions?\b",
        r"\beligib\w*\b",
        r"\bcashless\b",
        r"\breimbursement\b",
        r"\bguidelines?\b",
        r"\brequirements?\b",
        r"\bannual premium\b",
        r"\bpremium amount\b",
        r"\bhow (?:do|does|can|should) .+ submit\b",
        r"\bwhy (?:are|is|do|does|can) .+ reject",
        r"\bwhen (?:is|are|can) .+ approv",
        r"\bwhen (?:is|are|can) .+ reject",
        r"\bwhen (?:is|are|can) .+ pending",
        r"\bwhat causes\b",
        r"\bclaim submission\b"
    ]

    DATABASE_PATTERNS = [
        r"\bhow many (?!days\b|months\b|years\b)",
        r"\bnumber of\b",
        r"\btotal\b",
        r"\btop\b",
        r"\bhighest\b",
        r"\blargest\b",
        r"\bmaximum\b",
        r"\bmonthly\b",
        r"\btrends?\b",
        r"\bmultiple claims\b",
        r"\bwithout claims\b",
        r"\bno claims\b",
        r"\bstatus summary\b",
        r"\bstatus breakdown\b",
        r"\bshow\b",
        r"\blist\b",
        r"\bcount\b"
    ]

    HEALTHCARE_PATTERN = (
        r"\b(?:patients?|claims?|insurance|"
        r"polic(?:y|ies)|healthcare|hospital|"
        r"coverage|premium|appeal\w*|"
        r"cashless|reimbursement|"
        r"pre-existing|preexisting|"
        r"waiting period|rejection reasons)\b"
    )

    ID_PATTERN = (
        r"\b(?:POL\d+|P\d+|C\d+)\b"
    )

    def __init__(
        self,
        database_agent=None,
        document_agent=None,
        summary_agent=None
    ):

        super().__init__("Supervisor Agent")

        print("\nInitializing Supervisor Agent...")

        self.database_agent = (
            database_agent
            if database_agent is not None
            else DatabaseAgent()
        )

        # Load Document Agent only when required.
        self.document_agent = document_agent

        self.summary_agent = (
            summary_agent
            if summary_agent is not None
            else SummaryAgent()
        )

        self.query_decomposer = QueryDecomposer()

        print("Supervisor Agent initialized successfully")

    def get_document_agent(self):

        if self.document_agent is None:

            from agents.document_agent import DocumentAgent

            self.document_agent = DocumentAgent()

        return self.document_agent

    @staticmethod
    def normalize_question(question):

        return " ".join(
            question.strip().split()
        )

    @staticmethod
    def matches_any(question, patterns):

        return any(
            re.search(
                pattern,
                question,
                re.IGNORECASE
            )
            for pattern in patterns
        )

    def is_healthcare_question(self, question):

        return bool(
            re.search(
                self.HEALTHCARE_PATTERN,
                question,
                re.IGNORECASE
            )
            or re.search(
                self.ID_PATTERN,
                question,
                re.IGNORECASE
            )
        )

    def classify_single_question(self, question):

        q = self.normalize_question(question).lower()

        if not q:

            return "invalid"

        has_document_intent = self.matches_any(
            q,
            self.DOCUMENT_PATTERNS
        )

        has_database_intent = self.matches_any(
            q,
            self.DATABASE_PATTERNS
        )

        has_id = bool(
            re.search(
                self.ID_PATTERN,
                q,
                re.IGNORECASE
            )
        )

        if not (
            self.is_healthcare_question(q)
            or has_document_intent
        ):

            return "unsupported"

        # Document questions take precedence over
        # generic database keywords such as "show".

        if has_document_intent:

            return "document"

        if has_id:

            return "database"

        database_intent = (
            self.database_agent.identify_intent(q)
        )

        if database_intent != "unknown":

            return "database"

        if (
            has_database_intent
            and self.is_healthcare_question(q)
        ):

            return "database"

        if self.is_healthcare_question(q):

            return "document"

        return "unsupported"

    def split_basic_question(self, question):

        return self.query_decomposer.split_questions(
            question
        )

    def build_route_plan(self, question):

        return self.query_decomposer.decompose(
            question,
            classifier=self.classify_single_question
        )

    @staticmethod
    def get_route_from_plan(plan):

        routes = {
            item["route"]
            for item in plan
        }

        if "database" in routes and "document" in routes:

            return "both"

        if "database" in routes:

            return "database"

        if "document" in routes:

            return "document"

        return "unsupported"

    def identify_route(self, question):

        if not isinstance(question, str):

            return "invalid"

        if not question.strip():

            return "invalid"

        try:

            plan = self.build_route_plan(question)

            return self.get_route_from_plan(plan)

        except ValueError:

            return "invalid"

    def execute_agent(self, route, question, reason=None):

        try:

            if route == "database":

                response = self.database_agent.run(
                    question
                )

            elif route == "document":

                document_agent = (
                    self.get_document_agent()
                )

                response = document_agent.run(
                    question
                )

            else:

                return AgentResponse(
                    agent_name="Supervisor Agent",
                    question=question,
                    answer=reason or (
                        "This question is outside "
                        "the supported healthcare scope."
                    ),
                    status="no_information"
                )

            if not isinstance(
                response,
                AgentResponse
            ):

                raise TypeError(
                    "Agent returned an invalid response"
                )

            return response

        except Exception as error:

            agent_names = {
                "database": "Database Agent",
                "document": "Document Agent"
            }

            return AgentResponse(
                agent_name=agent_names.get(
                    route,
                    "Unknown Agent"
                ),
                question=question,
                answer=(
                    "Unable to retrieve "
                    "a verified answer."
                ),
                status="error",
                error=str(error)
            )

    def run(self, question: str) -> AgentResponse:

        start_time = time.perf_counter()

        if not isinstance(question, str):

            return self.error_response(
                "",
                "Question must be a string"
            )

        question = self.normalize_question(question)

        if not question:

            return self.error_response(
                question,
                "Question cannot be empty"
            )

        if len(question) > self.MAX_QUESTION_LENGTH:

            return self.error_response(
                question,
                "Question exceeds maximum allowed length"
            )

        try:

            route_plan = self.build_route_plan(
                question
            )

            selected_route = self.get_route_from_plan(
                route_plan
            )

            print(
                f"\nSelected route: {selected_route}"
            )

            if selected_route == "unsupported":

                reasons = [
                    item["reason"]
                    for item in route_plan
                    if item.get("reason")
                ]

                fallback_answer = (
                    " ".join(dict.fromkeys(reasons))
                    if reasons
                    else (
                        "I can help with healthcare "
                        "insurance policies, claims, "
                        "patient records and claim guidelines."
                    )
                )

                response = self.fallback_response(
                    question,
                    fallback_answer
                )

                response.metadata.update({
                    "route": "unsupported",
                    "agents_used": [],
                    "route_plan": route_plan,
                    "routing_method": "rule_based_with_decomposition",
                    "response_time": round(
                        time.perf_counter() - start_time,
                        4
                    )
                })

                return response

            agent_responses = []

            execution_details = []

            for item in route_plan:

                subquestion = item["question"]

                route = item["route"]

                agent_start = time.perf_counter()

                print(
                    f"Routing to {route}: {subquestion}"
                )

                response = self.execute_agent(
                    route,
                    subquestion,
                    reason=item.get("reason")
                )

                agent_responses.append(response)

                execution_details.append({
                    "route": route,
                    "question": subquestion,
                    "agent_name": response.agent_name,
                    "status": response.status,
                    "response_time": round(
                        time.perf_counter() - agent_start,
                        4
                    )
                })

            print("\nCombining agent responses...")

            final_response = self.summary_agent.run(
                question,
                agent_responses
            )

            final_response.agent_name = self.agent_name

            final_response.metadata.update({
                "route": selected_route,
                "route_plan": route_plan,
                "routing_method": "rule_based_with_decomposition",
                "execution_details": execution_details,
                "subquestion_count": len(route_plan),
                "query_decomposition_used": True,
                "total_response_time": round(
                    time.perf_counter() - start_time,
                    4
                )
            })

            return final_response

        except Exception as error:

            return self.error_response(
                question,
                error
            )


# --------------------------------------------------
# Simulated Document Agent for unit testing.
# No Ollama calls are required for these tests.
# --------------------------------------------------

class MockDocumentAgent(BaseAgent):

    def __init__(self):

        super().__init__("Document Agent")

        self.call_count = 0

    def run(self, question):

        self.call_count += 1

        q = question.lower()

        if "annual premium" in q:

            return self.fallback_response(
                question,
                "The requested information is "
                "not available in the documents."
            )

        if "appeal" in q:

            return self.success_response(
                question=question,
                answer=(
                    "The appeal deadline is 30 days "
                    "from the rejection notification [2]"
                ),
                sources=[
                    {
                        "source_id": 2,
                        "document": "Claim_Guidelines.pdf",
                        "page": 1,
                        "chunk_id": "CHUNK_0003",
                        "evidence": [
                            "Claim Appeal Process Patients "
                            "can request a review of rejected "
                            "claims by submitting supporting "
                            "documents within 30 days of the "
                            "rejection notification."
                        ]
                    }
                ]
            )

        if "waiting period" in q:

            return self.success_response(
                question=question,
                answer=(
                    "The waiting period for "
                    "pre-existing conditions is "
                    "24 months [1]"
                ),
                sources=[
                    {
                        "source_id": 1,
                        "document": "Insurance_Policy.pdf",
                        "page": 1,
                        "chunk_id": "CHUNK_0008",
                        "evidence": [
                            "Pre-existing conditions are "
                            "eligible after a waiting period "
                            "of 24 months under this mock "
                            "insurance policy."
                        ]
                    }
                ]
            )

        return self.fallback_response(question)


class FailingDocumentAgent(BaseAgent):

    def __init__(self):

        super().__init__("Document Agent")

    def run(self, question):

        raise RuntimeError(
            "Simulated Ollama connection failure"
        )


def run_routing_tests(agent):

    test_cases = [
        (
            "How many approved claims are there?",
            "database"
        ),
        (
            "Show pending claims",
            "database"
        ),
        (
            "Show rejected claims",
            "database"
        ),
        (
            "Show patient P101",
            "database"
        ),
        (
            "Show claim C304",
            "database"
        ),
        (
            "Show policy POL204",
            "database"
        ),
        (
            "Show top 5 patients by claim amount",
            "database"
        ),
        (
            "Show monthly claim trends",
            "database"
        ),
        (
            "Show patients without claims",
            "database"
        ),
        (
            "What documents are required for claims?",
            "document"
        ),
        (
            "What is the waiting period for "
            "pre-existing conditions?",
            "document"
        ),
        (
            "What is the appeal deadline?",
            "document"
        ),
        (
            "Why are insurance claims rejected?",
            "document"
        ),
        (
            "What is the annual premium amount?",
            "document"
        ),
        (
            "How long does claim processing take?",
            "document"
        ),
        (
            "How many claims were rejected, "
            "and what is the appeal deadline?",
            "both"
        ),
        (
            "Show approved claims and what documents "
            "are required for insurance claims?",
            "both"
        ),
        (
            "How do I install Kubernetes?",
            "unsupported"
        ),
        (
            "What is the capital of France?",
            "unsupported"
        ),
        (
            "",
            "invalid"
        )
    ]

    passed = 0

    print("\n" + "=" * 70)
    print("SUPERVISOR ROUTING TESTS")
    print("=" * 70)

    for number, (question, expected) in enumerate(
        test_cases,
        start=1
    ):

        actual = agent.identify_route(question)

        success = actual == expected

        print(f"\nTest {number}/{len(test_cases)}")
        print(f"Question: {question}")
        print(f"Expected route: {expected}")
        print(f"Actual route: {actual}")

        if success:

            passed += 1

            print("TEST RESULT: PASSED")

        else:

            print("TEST RESULT: FAILED")

    return passed, len(test_cases)


def run_execution_tests(agent):

    test_cases = [
        {
            "name": "Database execution",
            "question": (
                "How many approved claims are there?"
            ),
            "status": "success",
            "check": lambda r:
                "6 approved claims" in r.answer
                and "327,000" in r.answer
                and r.metadata["route"] == "database"
        },
        {
            "name": "Document execution",
            "question": (
                "What is the waiting period for "
                "pre-existing conditions?"
            ),
            "status": "success",
            "check": lambda r:
                "24 months" in r.answer
                and r.metadata["route"] == "document"
        },
        {
            "name": "Combined execution",
            "question": (
                "How many claims were rejected, "
                "and what is the appeal deadline?"
            ),
            "status": "success",
            "check": lambda r:
                "3 rejected claims" in r.answer
                and "68,000" in r.answer
                and "30 days" in r.answer
                and len(r.sources) == 2
                and r.metadata["route"] == "both"
        },
        {
            "name": "Unknown patient",
            "question": "Show patient P999",
            "status": "no_information",
            "check": lambda r:
                not r.sources
        },
        {
            "name": "Missing document information",
            "question": "What is the annual premium?",
            "status": "no_information",
            "check": lambda r:
                not r.sources
        },
        {
            "name": "Partial information",
            "question": (
                "Show rejected claims and "
                "what is the annual premium?"
            ),
            "status": "partial_success",
            "check": lambda r:
                "3 rejected claims" in r.answer
                and "not available" in r.answer
                and len(r.sources) == 1
        },
        {
            "name": "Unsupported question",
            "question": "How do I install Kubernetes?",
            "status": "no_information",
            "check": lambda r:
                r.metadata["route"] == "unsupported"
                and not r.sources
        },
        {
            "name": "Empty question",
            "question": "",
            "status": "error",
            "check": lambda r:
                r.error == "Question cannot be empty"
        },
        {
            "name": "Invalid input type",
            "question": None,
            "status": "error",
            "check": lambda r:
                r.error == "Question must be a string"
        },
        {
            "name": "Maximum question length",
            "question": "a" * 2001,
            "status": "error",
            "check": lambda r:
                "maximum allowed length" in r.error
        }
    ]

    passed = 0

    print("\n" + "=" * 70)
    print("SUPERVISOR EXECUTION TESTS")
    print("=" * 70)

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        print(
            f"\nExecution test "
            f"{number}/{len(test_cases)}"
        )

        print(f"Test name: {test['name']}")

        try:

            response = agent.run(
                test["question"]
            )

            display_agent_response(response)

            success = (
                response.status == test["status"]
                and test["check"](response)
            )

            if success:

                passed += 1

                print("TEST RESULT: PASSED")

            else:

                print("TEST RESULT: FAILED")

        except Exception as error:

            print(f"TEST ERROR: {error}")

    return passed, len(test_cases)


def run_resilience_tests(agent):

    passed = 0

    total = 3

    print("\n" + "=" * 70)
    print("SUPERVISOR RESILIENCE TESTS")
    print("=" * 70)

    # Test 1: Database requests should not call
    # the Document Agent.

    before = agent.document_agent.call_count

    response = agent.run(
        "How many approved claims are there?"
    )

    after = agent.document_agent.call_count

    if (
        response.status == "success"
        and before == after
    ):

        passed += 1

        print(
            "1. Unnecessary document execution: PASSED"
        )

    else:

        print(
            "1. Unnecessary document execution: FAILED"
        )

    # Test 2: Preserve database results when
    # the Document Agent raises an exception.

    failing_supervisor = SupervisorAgent(
        database_agent=agent.database_agent,
        document_agent=FailingDocumentAgent(),
        summary_agent=agent.summary_agent
    )

    response = failing_supervisor.run(
        "Show rejected claims and "
        "what is the appeal deadline?"
    )

    if (
        response.status == "partial_success"
        and "3 rejected claims" in response.answer
        and len(response.sources) == 1
    ):

        passed += 1

        print("2. Partial agent failure: PASSED")

    else:

        print("2. Partial agent failure: FAILED")

    # Test 3: Unsupported requests must not
    # call the Document Agent.

    before = agent.document_agent.call_count

    response = agent.run(
        "How do I install Kubernetes?"
    )

    after = agent.document_agent.call_count

    if (
        response.status == "no_information"
        and before == after
    ):

        passed += 1

        print("3. Unsupported query isolation: PASSED")

    else:

        print("3. Unsupported query isolation: FAILED")

    return passed, total


def run_tests():

    supervisor = SupervisorAgent(
        document_agent=MockDocumentAgent()
    )

    routing_passed, routing_total = (
        run_routing_tests(supervisor)
    )

    execution_passed, execution_total = (
        run_execution_tests(supervisor)
    )

    resilience_passed, resilience_total = (
        run_resilience_tests(supervisor)
    )

    total_passed = (
        routing_passed
        + execution_passed
        + resilience_passed
    )

    total_tests = (
        routing_total
        + execution_total
        + resilience_total
    )

    print("\n" + "=" * 70)
    print("SUPERVISOR AGENT TEST SUMMARY")
    print("=" * 70)

    print(
        f"Routing tests: "
        f"{routing_passed}/{routing_total}"
    )

    print(
        f"Execution tests: "
        f"{execution_passed}/{execution_total}"
    )

    print(
        f"Resilience tests: "
        f"{resilience_passed}/{resilience_total}"
    )

    print(f"\nTotal tests: {total_tests}")

    print(f"Passed tests: {total_passed}")

    print(
        f"Failed tests: "
        f"{total_tests - total_passed}"
    )

    print(
        f"Test pass rate: "
        f"{total_passed / total_tests * 100:.2f}%"
    )

    if total_passed == total_tests:

        print(
            "All Supervisor Agent tests "
            "passed successfully!"
        )

    else:

        print(
            "Some Supervisor Agent tests "
            "require further review."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
