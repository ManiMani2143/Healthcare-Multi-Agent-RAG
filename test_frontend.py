
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from frontend.api_client import HealthcareAPIClient


BASE_DIR = Path(__file__).resolve().parent
APP_FILE = BASE_DIR / "frontend" / "app.py"
TIMEOUT = 120


class TestHealthcareFrontend(unittest.TestCase):

    def setUp(self):

        self.app = AppTest.from_file(
            str(APP_FILE),
            default_timeout=TIMEOUT
        )

        self.app.run()
        self.assert_no_exception()

    def assert_no_exception(self):

        self.assertEqual(
            len(self.app.exception),
            0,
            str(self.app.exception)
        )

    def navigate(self, page):

        self.app.radio(
            key="navigation_page"
        ).set_value(page).run()

        self.assert_no_exception()

    def find_button(self, label):

        for button in self.app.button:

            if button.label == label:
                return button

        self.fail(f"Button not found: {label}")

    def get_metric(self, label):

        for metric in self.app.metric:

            if metric.label == label:
                return metric.value

        self.fail(f"Metric not found: {label}")

    # Test 1 - Application startup

    def test_01_application_loads(self):

        self.assert_no_exception()

        self.assertTrue(
            len(self.app.header) > 0
        )

    # Test 2 - Navigation

    def test_02_navigation_options(self):

        navigation = self.app.radio(
            key="navigation_page"
        )

        self.assertEqual(
            list(navigation.options),
            [
                "Chat Assistant",
                "Claims Explorer",
                "Documents",
                "Analytics Dashboard"
            ]
        )

    # Test 3 - Backend health

    def test_03_backend_health(self):

        health = self.app.session_state[
            "api_health"
        ]

        self.assertEqual(
            health["status"],
            "healthy"
        )

    # Test 4 - Ollama model

    def test_04_ollama_model_available(self):

        health = self.app.session_state[
            "api_health"
        ]

        self.assertTrue(
            health["components"]["ollama"]
            ["model_available"]
        )

    # Test 5 - Initial chat history

    def test_05_initial_chat_history(self):

        self.assertEqual(
            len(
                self.app.session_state["messages"]
            ),
            0
        )

    # Test 6 - Suggested questions

    def test_06_suggested_questions(self):

        labels = [
            button.label
            for button in self.app.button
        ]

        self.assertIn(
            "Show approved claims",
            labels
        )

        self.assertIn(
            "Show pending claims",
            labels
        )

        self.assertIn(
            "Show rejected claims",
            labels
        )

    # Test 7 - Database chatbot

    def test_07_database_chatbot(self):

        self.app.chat_input[0].set_value(
            "Show approved claims"
        ).run()

        self.assert_no_exception()

        messages = self.app.session_state[
            "messages"
        ]

        self.assertEqual(len(messages), 2)

        response = messages[-1]["response"]

        self.assertEqual(
            response["status"],
            "success"
        )

        self.assertIn(
            "327000",
            response["answer"].replace(",", "")
        )

    # Test 8 - Suggested question execution

    def test_08_suggested_question_execution(self):

        self.find_button(
            "Show pending claims"
        ).click().run()

        self.assert_no_exception()

        messages = self.app.session_state[
            "messages"
        ]

        self.assertEqual(
            messages[0]["content"],
            "Show pending claims"
        )

        self.assertEqual(
            messages[-1]["response"]["status"],
            "success"
        )

    # Test 9 - Multiple chat questions

    def test_09_chat_history_multiple_questions(self):

        self.app.chat_input[0].set_value(
            "Show approved claims"
        ).run()

        self.app.chat_input[0].set_value(
            "Show rejected claims"
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            len(
                self.app.session_state["messages"]
            ),
            4
        )

        self.assertEqual(
            self.get_metric("Questions"),
            "2"
        )

    # Test 10 - Clear chat history

    def test_10_clear_chat_history(self):

        self.app.chat_input[0].set_value(
            "Show approved claims"
        ).run()

        self.find_button(
            "🗑️ Clear Chat History"
        ).click().run()

        self.assert_no_exception()

        self.assertEqual(
            len(
                self.app.session_state["messages"]
            ),
            0
        )

        self.assertEqual(
            self.get_metric("Questions"),
            "0"
        )

    # Test 11 - Source citations

    def test_11_source_citations(self):

        self.app.chat_input[0].set_value(
            "Show approved claims"
        ).run()

        self.assert_no_exception()

        response = self.app.session_state[
            "messages"
        ][-1]["response"]

        documents = [
            source["document"]
            for source in response["sources"]
        ]

        self.assertIn(
            "Claims.csv",
            documents
        )

        labels = [
            expander.label
            for expander in self.app.expander
        ]

        self.assertTrue(
            any(
                "Sources and Evidence" in label
                for label in labels
            )
        )

    # Test 12 - Agent execution details

    def test_12_agent_execution_details(self):

        self.app.chat_input[0].set_value(
            "Show approved claims"
        ).run()

        self.assert_no_exception()

        response = self.app.session_state[
            "messages"
        ][-1]["response"]

        self.assertIn(
            "Database Agent",
            response["metadata"]["agents_used"]
        )

        self.assertTrue(
            any(
                "Agent Execution Details" in e.label
                for e in self.app.expander
            )
        )

    # Test 13 - Unsupported questions

    def test_13_unsupported_question(self):

        self.app.chat_input[0].set_value(
            "How do I install Kubernetes?"
        ).run()

        self.assert_no_exception()

        response = self.app.session_state[
            "messages"
        ][-1]["response"]

        self.assertEqual(
            response["status"],
            "no_information"
        )

    # Test 14 - Claims page

    def test_14_claims_page(self):

        self.navigate("Claims Explorer")

        self.assertEqual(
            self.get_metric("Total Claims"),
            "12"
        )

        self.assertEqual(
            len(self.app.dataframe),
            1
        )

    # Test 15 - Approved claims

    def test_15_approved_claims_filter(self):

        self.navigate("Claims Explorer")

        self.app.selectbox[0].set_value(
            "Approved"
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            self.get_metric("Total Claims"),
            "6"
        )

    # Test 16 - Rejected claims

    def test_16_rejected_claims_filter(self):

        self.navigate("Claims Explorer")

        self.app.selectbox[0].set_value(
            "Rejected"
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            self.get_metric("Total Claims"),
            "3"
        )

    # Test 17 - Patient filter

    def test_17_patient_filter(self):

        self.navigate("Claims Explorer")

        self.app.text_input[0].set_value(
            "P101"
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            self.get_metric("Total Claims"),
            "2"
        )

    # Test 18 - Policy filter

    def test_18_policy_filter(self):

        self.navigate("Claims Explorer")

        self.app.text_input[1].set_value(
            "POL205"
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            self.get_metric("Total Claims"),
            "2"
        )

    # Test 19 - No matching claims

    def test_19_no_matching_claims(self):

        self.navigate("Claims Explorer")

        self.app.text_input[0].set_value(
            "P999"
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            self.get_metric("Total Claims"),
            "0"
        )

    # Test 20 - Claims pagination

    def test_20_claims_pagination(self):

        self.navigate("Claims Explorer")

        self.app.selectbox[1].set_value(
            5
        ).run()

        self.assert_no_exception()

        self.assertEqual(
            self.get_metric("Records Displayed"),
            "5"
        )

        self.find_button(
            "Next ➡"
        ).click().run()

        self.assert_no_exception()

        self.assertEqual(
            self.app.session_state["claims_page"],
            2
        )

        self.assertEqual(
            self.get_metric("Records Displayed"),
            "5"
        )

        self.find_button(
            "Next ➡"
        ).click().run()

        self.assert_no_exception()

        self.assertEqual(
            self.app.session_state["claims_page"],
            3
        )

        self.assertEqual(
            self.get_metric("Records Displayed"),
            "2"
        )

        self.find_button(
            "⬅ Previous"
        ).click().run()

        self.assert_no_exception()

        self.assertEqual(
            self.app.session_state["claims_page"],
            2
        )

    # Test 21 - Documents page

    def test_21_documents_page(self):

        self.navigate("Documents")

        self.assertEqual(
            self.get_metric("Total Documents"),
            "3"
        )

        self.assertEqual(
            self.get_metric("Indexed Documents"),
            "3"
        )

    # Test 22 - Document inventory

    def test_22_document_inventory(self):

        self.navigate("Documents")

        dataframe = self.app.dataframe[0].value

        filenames = set(
            dataframe["Filename"].tolist()
        )

        self.assertEqual(
            filenames,
            {
                "Claim_Guidelines.pdf",
                "Healthcare_FAQ.txt",
                "Insurance_Policy.pdf"
            }
        )

    # Test 23 - Analytics placeholder

    def test_23_dashboard_navigation(self):

        self.app.radio(
            key="navigation_page"
        ).set_value(
            "Analytics Dashboard"
        ).run()

        self.assertFalse(self.app.exception)

        self.assertTrue(
            any(
                item.label == "Total Claims"
                for item in self.app.metric
            )
        )

    def test_24_health_refresh(self):

        self.find_button(
            "🔄 Refresh System Status"
        ).click().run()

        self.assert_no_exception()

        self.assertEqual(
            self.app.session_state[
                "api_health"
            ]["status"],
            "healthy"
        )

    # Test 25 - Backend offline handling

    def test_25_backend_offline_handling(self):

        with patch.object(
            HealthcareAPIClient,
            "get_health",
            return_value={
                "status": "error",
                "message": "Simulated backend offline",
                "error_type": "connection_error"
            }
        ):

            self.find_button(
                "🔄 Refresh System Status"
            ).click().run()

            self.assert_no_exception()

            self.assertEqual(
                self.app.session_state[
                    "api_health"
                ]["status"],
                "error"
            )

            self.assertTrue(
                any(
                    "Backend Offline" in item.value
                    for item in self.app.error
                )
            )

    # Test 26 - Chat API error handling

    def test_26_chat_api_error_handling(self):

        with patch.object(
            HealthcareAPIClient,
            "ask",
            return_value={
                "status": "error",
                "message": "Simulated API failure",
                "error_type": "server_error"
            }
        ):

            self.app.chat_input[0].set_value(
                "Show approved claims"
            ).run()

            self.assert_no_exception()

            self.assertTrue(
                any(
                    "Simulated API failure" in item.value
                    for item in self.app.error
                )
            )

    # Test 27 - Degraded health handling

    def test_27_degraded_health_handling(self):

        with patch.object(
            HealthcareAPIClient,
            "get_health",
            return_value={
                "status": "degraded",
                "components": {
                    "backend": {
                        "status": "healthy"
                    },
                    "project_files": {
                        "status": "healthy"
                    },
                    "supervisor_agent": {
                        "status": "initialized"
                    },
                    "documents": {
                        "status": "healthy"
                    },
                    "ollama": {
                        "server_available": False,
                        "model_available": False,
                        "model": "qwen2.5:3b"
                    }
                }
            }
        ):

            self.find_button(
                "🔄 Refresh System Status"
            ).click().run()

            self.assert_no_exception()

            self.assertTrue(
                any(
                    "System Degraded" in item.value
                    for item in self.app.warning
                )
            )

    # Test 28 - Partial success handling

    def test_28_partial_success_handling(self):

        with patch.object(
            HealthcareAPIClient,
            "ask",
            return_value={
                "status": "partial_success",
                "answer": "Appeal deadline is 30 days.",
                "sources": [],
                "metadata": {},
                "response_time": 0.01
            }
        ):

            self.app.chat_input[0].set_value(
                "Show approved claims in March "
                "and what is the appeal deadline?"
            ).run()

            self.assert_no_exception()

            self.assertTrue(
                any(
                    "Some parts of your question"
                    in item.value
                    for item in self.app.warning
                )
            )


if __name__ == "__main__":

    print("=" * 65)
    print("HEALTHCARE STREAMLIT FRONTEND TESTING")
    print("=" * 65)

    unittest.main(verbosity=2)
