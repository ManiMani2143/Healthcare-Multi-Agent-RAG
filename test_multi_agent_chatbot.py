
import json
import time
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agents.base_agent import AgentResponse
from agents.supervisor_agent import SupervisorAgent
from agents.supervisor_agent import MockDocumentAgent

from multi_agent_chatbot import (
    HealthcareMultiAgentChatbot
)


class FailingSupervisor:

    def run(self, question):

        raise RuntimeError(
            "Simulated Supervisor Agent failure"
        )


class InvalidResponseSupervisor:

    def run(self, question):

        return "Invalid response format"


class TestHealthcareChatbot(unittest.TestCase):

    def setUp(self):

        self.supervisor = SupervisorAgent(
            document_agent=MockDocumentAgent()
        )

        self.chatbot = HealthcareMultiAgentChatbot(
            supervisor=self.supervisor
        )


    def test_01_initialization(self):

        self.assertIsNotNone(
            self.chatbot.supervisor
        )

        self.assertEqual(
            self.chatbot.get_history(),
            []
        )


    def test_02_database_question(self):

        result = self.chatbot.ask(
            "Show approved claims"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertIn(
            "6 approved claims",
            result["answer"]
        )

        self.assertIn(
            "327,000",
            result["answer"]
        )

        self.assertEqual(
            result["metadata"]["route"],
            "database"
        )


    def test_03_document_question(self):

        result = self.chatbot.ask(
            "What is the waiting period "
            "for pre-existing conditions?"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertIn(
            "24 months",
            result["answer"]
        )

        self.assertEqual(
            result["metadata"]["route"],
            "document"
        )


    def test_04_combined_question(self):

        result = self.chatbot.ask(
            "Show rejected claims "
            "and their appeal deadline"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertIn(
            "3 rejected claims",
            result["answer"]
        )

        self.assertIn(
            "30 days",
            result["answer"]
        )

        self.assertEqual(
            result["metadata"]["route"],
            "both"
        )


    def test_05_response_structure(self):

        result = self.chatbot.ask(
            "Show approved claims"
        )

        required_fields = {
            "agent_name",
            "question",
            "answer",
            "status",
            "sources",
            "data",
            "metadata",
            "error",
            "response_time",
            "timestamp"
        }

        self.assertTrue(
            required_fields.issubset(
                result.keys()
            )
        )


    def test_06_source_validation(self):

        result = self.chatbot.ask(
            "Show approved claims"
        )

        source_names = {
            source["document"]
            for source in result["sources"]
        }

        self.assertIn(
            "Claims.csv",
            source_names
        )

        self.assertIn(
            "[1]",
            result["answer"]
        )


    def test_07_conversation_history(self):

        self.chatbot.ask(
            "Show approved claims"
        )

        self.chatbot.ask(
            "Show rejected claims"
        )

        history = self.chatbot.get_history()

        self.assertEqual(
            len(history),
            2
        )

        self.assertEqual(
            history[0]["question"],
            "Show approved claims"
        )

        self.assertEqual(
            history[1]["question"],
            "Show rejected claims"
        )


    def test_08_empty_session_statistics(self):

        stats = self.chatbot.get_statistics()

        self.assertEqual(
            stats["total_questions"],
            0
        )

        self.assertEqual(
            stats["average_response_time"],
            0
        )

        self.assertEqual(
            stats["error_responses"],
            0
        )


    def test_09_session_statistics(self):

        self.chatbot.ask(
            "Show approved claims"
        )

        self.chatbot.ask(
            "Show rejected claims"
        )

        self.chatbot.ask(
            "How do I install Kubernetes?"
        )

        stats = self.chatbot.get_statistics()

        self.assertEqual(
            stats["total_questions"],
            3
        )

        self.assertEqual(
            stats["successful_responses"],
            2
        )

        self.assertEqual(
            stats["no_information_responses"],
            1
        )

        self.assertEqual(
            stats["error_responses"],
            0
        )


    def test_10_unsupported_question(self):

        result = self.chatbot.ask(
            "How do I install Kubernetes?"
        )

        self.assertEqual(
            result["status"],
            "no_information"
        )

        self.assertEqual(
            result["sources"],
            []
        )


    def test_11_unsupported_date_filter(self):

        result = self.chatbot.ask(
            "Show approved claims in March"
        )

        self.assertEqual(
            result["status"],
            "no_information"
        )

        self.assertIn(
            "date filters",
            result["answer"].lower()
        )

        self.assertEqual(
            result["sources"],
            []
        )


    def test_12_partial_response(self):

        result = self.chatbot.ask(
            "Show approved claims in March "
            "and what is the appeal deadline?"
        )

        self.assertEqual(
            result["status"],
            "partial_success"
        )

        self.assertIn(
            "30 days",
            result["answer"]
        )

        self.assertIn(
            "date filters",
            result["answer"].lower()
        )

        stats = self.chatbot.get_statistics()

        self.assertEqual(
            stats["partial_responses"],
            1
        )


    def test_13_empty_question(self):

        result = self.chatbot.ask("")

        self.assertEqual(
            result["status"],
            "error"
        )


    def test_14_supervisor_failure(self):

        chatbot = HealthcareMultiAgentChatbot(
            supervisor=FailingSupervisor()
        )

        result = chatbot.ask(
            "Show approved claims"
        )

        self.assertEqual(
            result["status"],
            "error"
        )

        self.assertIn(
            "Simulated Supervisor Agent failure",
            result["error"]
        )

        self.assertEqual(
            chatbot.get_statistics()[
                "error_responses"
            ],
            1
        )


    def test_15_invalid_supervisor_response(self):

        chatbot = HealthcareMultiAgentChatbot(
            supervisor=InvalidResponseSupervisor()
        )

        result = chatbot.ask(
            "Show approved claims"
        )

        self.assertEqual(
            result["status"],
            "error"
        )

        self.assertIn(
            "Invalid response",
            result["error"]
        )


    def test_16_response_time(self):

        result = self.chatbot.ask(
            "Show approved claims"
        )

        self.assertIsInstance(
            result["response_time"],
            (int, float)
        )

        self.assertGreaterEqual(
            result["response_time"],
            0
        )


    def test_17_clear_history(self):

        self.chatbot.ask(
            "Show approved claims"
        )

        self.chatbot.clear_history()

        self.assertEqual(
            self.chatbot.get_history(),
            []
        )

        self.assertEqual(
            self.chatbot.get_statistics()[
                "total_questions"
            ],
            0
        )


    def test_18_json_export(self):

        self.chatbot.ask(
            "Show approved claims"
        )

        with TemporaryDirectory() as directory:

            with patch(
                "multi_agent_chatbot.REPORT_DIR",
                Path(directory)
            ):

                report_path = (
                    self.chatbot.export_session()
                )

                self.assertTrue(
                    report_path.exists()
                )

                with open(
                    report_path,
                    encoding="utf-8"
                ) as file:

                    report = json.load(file)

                self.assertEqual(
                    report["statistics"][
                        "total_questions"
                    ],
                    1
                )

                self.assertEqual(
                    len(
                        report["conversation_history"]
                    ),
                    1
                )

                self.assertEqual(
                    report["data_type"],
                    "Synthetic demonstration data"
                )


    def test_19_json_serialization(self):

        result = self.chatbot.ask(
            "Show patient P101"
        )

        serialized = json.dumps(
            result,
            allow_nan=False
        )

        restored = json.loads(serialized)

        self.assertEqual(
            restored["status"],
            "success"
        )

        self.assertIn(
            "P101",
            restored["answer"]
        )


    def test_20_multiple_patient_queries(self):

        result = self.chatbot.ask(
            "Show patient P101 and P105"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertIn(
            "P101",
            result["answer"]
        )

        self.assertIn(
            "P105",
            result["answer"]
        )

        self.assertIn(
            "70,000",
            result["answer"]
        )

        self.assertIn(
            "180,000",
            result["answer"]
        )

        self.assertEqual(
            len(
                result["metadata"]["route_plan"]
            ),
            2
        )


def run_tests():

    print("\n" + "=" * 70)

    print("HEALTHCARE MULTI-AGENT CHATBOT TESTING")

    print("=" * 70)

    start_time = time.perf_counter()

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        TestHealthcareChatbot
    )

    runner = unittest.TextTestRunner(
        verbosity=2
    )

    result = runner.run(suite)

    elapsed = round(
        time.perf_counter() - start_time,
        2
    )

    total = result.testsRun

    failed = len(result.failures)

    errors = len(result.errors)

    skipped = len(result.skipped)

    passed = total - failed - errors - skipped

    pass_rate = (
        passed / total * 100
        if total
        else 0
    )

    print("\n" + "=" * 70)

    print("CHATBOT AUTOMATED TEST SUMMARY")

    print("=" * 70)

    print(f"Total tests: {total}")
    print(f"Passed tests: {passed}")
    print(f"Failed tests: {failed}")
    print(f"Error tests: {errors}")
    print(f"Skipped tests: {skipped}")
    print(f"Test pass rate: {pass_rate:.2f}%")
    print(f"Total execution time: {elapsed} seconds")

    if result.wasSuccessful() and skipped == 0:

        print(
            "\nAll chatbot automated tests "
            "passed successfully!"
        )

    else:

        print(
            "\nSome chatbot tests require review."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
