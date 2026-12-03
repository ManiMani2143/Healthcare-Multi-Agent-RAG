
import unittest

from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from agents.base_agent import AgentResponse
from backend.main import app
from backend.services import HealthcareService


class TestAPIResilience(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        print("\n" + "=" * 65)
        print("HEALTHCARE API - FAILURE AND RESILIENCE TESTS")
        print("=" * 65)

        cls.client = TestClient(
            app,
            raise_server_exceptions=False
        )

        cls.client.__enter__()

        cls.service = app.state.service

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def test_01_ollama_unavailable(self):

        with patch.object(
            self.service,
            "check_ollama",
            return_value={
                "status": "unavailable",
                "server_available": False,
                "model": "qwen2.5:3b",
                "model_available": False
            }
        ):

            response = self.client.get("/health")

            self.assertEqual(
                response.status_code, 200
            )

            data = response.json()

            self.assertEqual(
                data["status"], "degraded"
            )

            self.assertFalse(
                data["components"]["ollama"]
                ["server_available"]
            )

    def test_02_ollama_model_missing(self):

        with patch.object(
            self.service,
            "check_ollama",
            return_value={
                "status": "degraded",
                "server_available": True,
                "model": "qwen2.5:3b",
                "model_available": False
            }
        ):

            response = self.client.get("/health")

            self.assertEqual(
                response.status_code, 200
            )

            data = response.json()

            self.assertEqual(
                data["status"], "degraded"
            )

            self.assertFalse(
                data["components"]["ollama"]
                ["model_available"]
            )

    def test_03_missing_project_files(self):

        with patch(
            "backend.services.validate_project_files",
            return_value={
                "valid": False,
                "missing_files": ["Claims.csv"]
            }
        ):

            response = self.client.get("/health")

            self.assertEqual(
                response.status_code, 503
            )

            data = response.json()

            self.assertEqual(
                data["status"], "unhealthy"
            )

            self.assertEqual(
                data["components"]["project_files"]
                ["missing_file_count"],
                1
            )

    def test_04_supervisor_exception(self):

        with patch.object(
            self.service.supervisor,
            "run",
            side_effect=RuntimeError(
                "Simulated internal failure"
            )
        ):

            response = self.client.post(
                "/ask",
                json={
                    "question": "Show approved claims"
                }
            )

            self.assertEqual(
                response.status_code, 500
            )

            data = response.json()

            self.assertEqual(
                data["status"], "error"
            )

            self.assertEqual(
                data["error"],
                "Internal processing error"
            )

            self.assertNotIn(
                "Simulated internal failure",
                response.text
            )

    def test_05_agent_error_response(self):

        mock_response = AgentResponse(
            agent_name="Supervisor Agent",
            question="Show approved claims",
            answer="Unable to process request.",
            status="error",
            sources=[],
            data=None,
            metadata={},
            error="Sensitive internal error"
        )

        with patch.object(
            self.service.supervisor,
            "run",
            return_value=mock_response
        ):

            response = self.client.post(
                "/ask",
                json={
                    "question": "Show approved claims"
                }
            )

            self.assertEqual(
                response.status_code, 500
            )

            data = response.json()

            self.assertEqual(
                data["status"], "error"
            )

            self.assertEqual(
                data["error"],
                "Agent processing failed"
            )

            self.assertNotIn(
                "Sensitive internal error",
                response.text
            )

    def test_06_claims_service_failure(self):

        with patch.object(
            self.service,
            "get_claims",
            side_effect=RuntimeError(
                "Simulated CSV read failure"
            )
        ):

            response = self.client.get("/claims")

            self.assertEqual(
                response.status_code, 500
            )

            self.assertNotIn(
                "Simulated CSV read failure",
                response.text
            )

    def test_07_documents_service_failure(self):

        with patch.object(
            self.service,
            "get_documents",
            side_effect=RuntimeError(
                "Simulated metadata failure"
            )
        ):

            response = self.client.get(
                "/documents"
            )

            self.assertEqual(
                response.status_code, 500
            )

            self.assertNotIn(
                "Simulated metadata failure",
                response.text
            )

    def test_08_invalid_agent_response(self):

        with patch.object(
            self.service.supervisor,
            "run",
            return_value=None
        ):

            response = self.client.post(
                "/ask",
                json={
                    "question": "Show approved claims"
                }
            )

            self.assertEqual(
                response.status_code, 500
            )

            self.assertEqual(
                response.json()["status"],
                "error"
            )

    def test_09_database_available_during_ollama_failure(self):

        with patch.object(
            self.service,
            "check_ollama",
            return_value={
                "status": "unavailable",
                "server_available": False,
                "model": "qwen2.5:3b",
                "model_available": False
            }
        ):

            health = self.client.get("/health")

            self.assertEqual(
                health.json()["status"],
                "degraded"
            )

            response = self.client.post(
                "/ask",
                json={
                    "question": "Show approved claims"
                }
            )

            self.assertEqual(
                response.status_code, 200
            )

            data = response.json()

            self.assertEqual(
                data["status"], "success"
            )

            self.assertIn(
                "327000",
                data["answer"].replace(",", "")
            )

    def test_10_recovery_after_failure(self):

        with patch.object(
            self.service.supervisor,
            "run",
            side_effect=RuntimeError(
                "Temporary simulated failure"
            )
        ):

            failed_response = self.client.post(
                "/ask",
                json={
                    "question": "Show approved claims"
                }
            )

            self.assertEqual(
                failed_response.status_code,
                500
            )

        recovered_response = self.client.post(
            "/ask",
            json={
                "question": "Show approved claims"
            }
        )

        self.assertEqual(
            recovered_response.status_code,
            200
        )

        data = recovered_response.json()

        self.assertEqual(
            data["status"], "success"
        )

        self.assertIn(
            "327000",
            data["answer"].replace(",", "")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
