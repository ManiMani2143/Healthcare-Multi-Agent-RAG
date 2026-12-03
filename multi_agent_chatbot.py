
import time
import json

from datetime import datetime, timezone
from pathlib import Path

from agents.supervisor_agent import SupervisorAgent
from agents.base_agent import AgentResponse


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"


class HealthcareMultiAgentChatbot:

    def __init__(self, supervisor=None):

        print("Initializing Healthcare Multi-Agent Chatbot...")

        self.supervisor = (
            supervisor
            if supervisor is not None
            else SupervisorAgent()
        )

        self.history = []

        self.session_start = datetime.now(
            timezone.utc
        )

        print("Chatbot initialized successfully")


    def ask(self, question):

        start_time = time.perf_counter()

        try:

            response = self.supervisor.run(question)

            if not isinstance(response, AgentResponse):

                raise TypeError(
                    "Invalid response from Supervisor Agent"
                )

        except Exception as error:

            response = AgentResponse(
                agent_name="Healthcare Chatbot",
                question=str(question),
                answer=(
                    "Unable to process your request. "
                    "Please try again."
                ),
                status="error",
                error=str(error)
            )

        response_time = round(
            time.perf_counter() - start_time,
            4
        )

        result = response.to_dict()

        result["response_time"] = response_time

        result["timestamp"] = datetime.now(
            timezone.utc
        ).isoformat()

        self.history.append(result)

        return result


    def get_history(self):

        return self.history.copy()


    def clear_history(self):

        self.history.clear()

        self.session_start = datetime.now(
            timezone.utc
        )


    def get_statistics(self):

        total = len(self.history)

        successful = sum(
            item["status"] == "success"
            for item in self.history
        )

        partial = sum(
            item["status"] == "partial_success"
            for item in self.history
        )

        no_information = sum(
            item["status"] == "no_information"
            for item in self.history
        )

        errors = sum(
            item["status"] == "error"
            for item in self.history
        )

        response_times = [
            item["response_time"]
            for item in self.history
        ]

        average_response_time = (
            round(sum(response_times) / total, 2)
            if total
            else 0
        )

        return {
            "session_start": (
                self.session_start.isoformat()
            ),
            "total_questions": total,
            "successful_responses": successful,
            "partial_responses": partial,
            "no_information_responses": no_information,
            "error_responses": errors,
            "average_response_time": average_response_time,
            "total_processing_time": round(
                sum(response_times),
                2
            )
        }


    def export_session(self):

        REPORT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        file_path = (
            REPORT_DIR
            / f"chatbot_session_{timestamp}.json"
        )

        report = {
            "application": (
                "Healthcare Multi-Agent RAG Chatbot"
            ),
            "data_type": "Synthetic demonstration data",
            "statistics": self.get_statistics(),
            "conversation_history": self.history
        }

        with open(
            file_path,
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

        return file_path


def display_banner():

    print("\n" + "=" * 70)

    print("       HEALTHCARE MULTI-AGENT RAG CHATBOT")

    print("=" * 70)

    print("Database Engine : Pandas")
    print("Embedding Model : all-MiniLM-L6-v2")
    print("Vector Database : FAISS")
    print("Language Model  : Qwen 2.5:3B (default)")
    print("Architecture    : Multi-Agent RAG")

    print("-" * 70)

    print("Uses synthetic patient and insurance data.")
    print("For demonstration purposes only.")
    print("Do not enter real patient information.")

    print("-" * 70)

    print("Type 'help' to view available commands.")
    print("Type 'exit' to close the chatbot.")

    print("=" * 70)


def display_help():

    print("\nAVAILABLE COMMANDS")

    print("-" * 50)

    commands = {
        "help": "Show available commands",
        "examples": "Show supported questions",
        "history": "Display session history",
        "stats": "Display session statistics",
        "save": "Export session to JSON",
        "clear": "Clear current session history",
        "exit": "Close the chatbot",
        "quit": "Close the chatbot"
    }

    for command, description in commands.items():

        print(f"{command:<12} : {description}")


def display_examples():

    print("\nSUPPORTED QUESTIONS")

    print("-" * 70)

    examples = [
        "Show approved claims",
        "Show rejected claims",
        "Show approved and rejected claims",
        "Show patient P101",
        "Show patient P101 and P105",
        "Show claim C301 and C304",
        "Show policy POL204",
        "Show top 5 patients by claim amount",
        "Show patients without claims",
        "Show monthly claim trends",
        "What documents are required for insurance claims?",
        "What is the waiting period for pre-existing conditions?",
        "What is the deadline for appealing a rejected insurance claim?",
        "Show rejected claims and their appeal deadline",
        "Show highest claim and required claim documents"
    ]

    for number, question in enumerate(
        examples,
        start=1
    ):

        print(f"{number}. {question}")


def display_response(result):

    print("\n" + "=" * 70)

    print("CHATBOT RESPONSE")

    print("=" * 70)

    print("\nAnswer:")

    print(result.get("answer", ""))

    print("\nResponse details:")

    print("-" * 50)

    metadata = result.get("metadata", {})

    print(
        f"Status: {result.get('status', 'unknown')}"
    )

    print(
        f"Route: {metadata.get('route', 'unknown')}"
    )

    agents = metadata.get("agents_used", [])

    print(
        "Agents used: "
        + (", ".join(agents) if agents else "None")
    )

    print(
        f"Response time: "
        f"{result['response_time']:.2f} seconds"
    )

    route_plan = metadata.get("route_plan", [])

    if route_plan:

        print("\nQuery decomposition:")

        for number, item in enumerate(
            route_plan,
            start=1
        ):

            print(
                f"{number}. {item.get('question')}"
                f" --> {item.get('route')}"
            )

    sources = result.get("sources", [])

    print("\nSources:")

    print("-" * 50)

    if not sources:

        print("No verified sources available.")

    for number, source in enumerate(
        sources,
        start=1
    ):

        source_id = source.get(
            "source_id",
            number
        )

        document = source.get(
            "document",
            "Unknown source"
        )

        print(f"\n[{source_id}] {document}")

        if source.get("page") is not None:

            print(f"    Page: {source['page']}")

        if source.get("chunk_id"):

            print(
                f"    Chunk: {source['chunk_id']}"
            )

        if source.get("similarity_score") is not None:

            print(
                "    Similarity score: "
                f"{source['similarity_score']:.4f}"
            )

        evidence = source.get("evidence", [])

        for quote in evidence:

            print(f"    Evidence: {quote}")

    if result.get("status") == "error":

        print(
            "\nThe request could not be completed."
        )

    print("\n" + "=" * 70)


def display_history(chatbot):

    history = chatbot.get_history()

    print("\nCONVERSATION HISTORY")

    print("-" * 70)

    if not history:

        print("No questions asked in this session.")

        return

    for number, item in enumerate(
        history,
        start=1
    ):

        print(f"\nQuestion {number}:")

        print(item["question"])

        print(f"Answer: {item['answer']}")

        print(f"Status: {item['status']}")

        print(
            f"Response time: "
            f"{item['response_time']:.2f} seconds"
        )


def display_statistics(chatbot):

    statistics = chatbot.get_statistics()

    print("\nSESSION STATISTICS")

    print("=" * 60)

    print(
        "Total questions:",
        statistics["total_questions"]
    )

    print(
        "Successful responses:",
        statistics["successful_responses"]
    )

    print(
        "Partial responses:",
        statistics["partial_responses"]
    )

    print(
        "No information responses:",
        statistics["no_information_responses"]
    )

    print(
        "Error responses:",
        statistics["error_responses"]
    )

    print(
        "Average response time:",
        statistics["average_response_time"],
        "seconds"
    )

    print(
        "Total processing time:",
        statistics["total_processing_time"],
        "seconds"
    )

    print("=" * 60)


def run_chatbot():

    display_banner()

    try:

        chatbot = HealthcareMultiAgentChatbot()

    except Exception as error:

        print(f"Chatbot initialization failed: {error}")

        return

    while True:

        try:

            question = input(
                "\nYou: "
            ).strip()

            if not question:

                print("Please enter a question.")

                continue

            command = question.lower()

            if command in {"exit", "quit"}:

                display_statistics(chatbot)

                print("\nThank you for using the chatbot.")

                print("Session closed successfully.")

                break

            elif command == "help":

                display_help()

            elif command == "examples":

                display_examples()

            elif command == "history":

                display_history(chatbot)

            elif command == "stats":

                display_statistics(chatbot)

            elif command == "save":

                try:

                    file_path = chatbot.export_session()

                    print(
                        f"Session saved successfully: "
                        f"{file_path}"
                    )

                except Exception as error:

                    print(
                        f"Unable to save session: {error}"
                    )

            elif command == "clear":

                chatbot.clear_history()

                print(
                    "Conversation history and "
                    "session statistics cleared."
                )

            else:

                print(
                    "\nProcessing your question..."
                )

                result = chatbot.ask(question)

                display_response(result)

        except KeyboardInterrupt:

            print("\nOperation interrupted.")

            print(
                "Type 'exit' to close the chatbot."
            )

        except EOFError:

            print("\nSession closed.")

            break


if __name__ == "__main__":

    run_chatbot()
