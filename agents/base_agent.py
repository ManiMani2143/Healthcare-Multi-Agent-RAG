
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class AgentResponse:

    agent_name: str
    question: str
    answer: str

    status: str = "success"

    sources: list[dict[str, Any]] = field(
        default_factory=list
    )

    data: Any = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    error: str | None = None

    def to_dict(self):

        return asdict(self)


class BaseAgent(ABC):

    def __init__(self, agent_name: str):

        self.agent_name = agent_name

    @abstractmethod
    def run(self, question: str) -> AgentResponse:

        pass

    def success_response(
        self,
        question,
        answer,
        sources=None,
        data=None,
        metadata=None
    ):

        return AgentResponse(
            agent_name=self.agent_name,
            question=question,
            answer=answer,
            status="success",
            sources=sources or [],
            data=data,
            metadata=metadata or {}
        )

    def error_response(
        self,
        question,
        error
    ):

        return AgentResponse(
            agent_name=self.agent_name,
            question=question,
            answer="Unable to process the request.",
            status="error",
            error=str(error)
        )

    def fallback_response(
        self,
        question,
        answer=None
    ):

        return AgentResponse(
            agent_name=self.agent_name,
            question=question,
            answer=answer or (
                "The requested information "
                "is not available."
            ),
            status="no_information"
        )


if __name__ == "__main__":

    import json

    class TestAgent(BaseAgent):

        def __init__(self):

            super().__init__("Test Agent")

        def run(self, question):

            if not question.strip():

                return self.error_response(
                    question,
                    "Question cannot be empty"
                )

            return self.success_response(
                question=question,
                answer="Agent response format is working.",
                metadata={
                    "test": True
                }
            )

    agent = TestAgent()

    print("\nTEST 1: SUCCESS RESPONSE")

    response = agent.run(
        "Test agent communication"
    )

    print(
        json.dumps(
            response.to_dict(),
            indent=4
        )
    )

    assert response.status == "success"

    print("\nTEST 2: ERROR RESPONSE")

    response = agent.run("")

    print(
        json.dumps(
            response.to_dict(),
            indent=4
        )
    )

    assert response.status == "error"

    print("\nTEST 3: FALLBACK RESPONSE")

    response = agent.fallback_response(
        "Unknown information"
    )

    print(
        json.dumps(
            response.to_dict(),
            indent=4
        )
    )

    assert response.status == "no_information"

    print("\nAll base agent tests passed successfully!")
