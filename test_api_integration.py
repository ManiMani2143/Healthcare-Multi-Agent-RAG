
import os
import unittest
import httpx


BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
)

TIMEOUT = 420.0


class TestHealthcareAPIIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        print("\n" + "=" * 65)
        print("HEALTHCARE MULTI-AGENT RAG - API INTEGRATION TESTS")
        print("=" * 65)
        print(f"API URL: {BASE_URL}")

        cls.client = httpx.Client(
            base_url=BASE_URL,
            timeout=TIMEOUT
        )

        try:
            response = cls.client.get("/health")
            response.raise_for_status()
            print("API connectivity: SUCCESS")

        except httpx.HTTPError as exc:
            cls.client.close()
            raise RuntimeError(
                "API server is not reachable. Start Uvicorn."
            ) from exc

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        print("\nAPI integration testing completed.")

    def ask(self, question):
        response = self.client.post(
            "/ask",
            json={"question": question}
        )

        self.assertEqual(
            response.status_code,
            200,
            response.text
        )

        return response.json()

    def test_01_root_endpoint(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["application"],
            "Healthcare Multi-Agent RAG API"
        )

        self.assertEqual(data["version"], "1.0.0")

    def test_02_health_endpoint(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["status"], "healthy")

        self.assertEqual(
            data["components"]["project_files"]
            ["missing_file_count"],
            0
        )

        self.assertTrue(
            data["components"]["ollama"]
            ["model_available"]
        )

    def test_03_all_claims(self):
        response = self.client.get("/claims")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 12)
        self.assertEqual(data["returned_claims"], 12)
        self.assertEqual(
            data["total_claim_amount"], 557000
        )

        self.assertEqual(len(data["claims"]), 12)

    def test_04_approved_claims(self):
        response = self.client.get(
            "/claims",
            params={"status": "Approved"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 6)
        self.assertEqual(
            data["total_claim_amount"], 327000
        )

        self.assertTrue(
            all(
                claim["Claim_Status"] == "Approved"
                for claim in data["claims"]
            )
        )

    def test_05_pending_claims(self):
        response = self.client.get(
            "/claims",
            params={"status": "Pending"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 3)
        self.assertEqual(
            data["total_claim_amount"], 162000
        )

        self.assertTrue(
            all(
                claim["Claim_Status"] == "Pending"
                for claim in data["claims"]
            )
        )

    def test_06_rejected_claims(self):
        response = self.client.get(
            "/claims",
            params={"status": "Rejected"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 3)
        self.assertEqual(
            data["total_claim_amount"], 68000
        )

        self.assertTrue(
            all(
                claim["Claim_Status"] == "Rejected"
                for claim in data["claims"]
            )
        )

    def test_07_patient_filter(self):
        response = self.client.get(
            "/claims",
            params={"patient_id": "P101"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 2)
        self.assertEqual(
            data["total_claim_amount"], 70000
        )

    def test_08_policy_filter(self):
        response = self.client.get(
            "/claims",
            params={"policy_id": "POL205"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 2)
        self.assertEqual(
            data["total_claim_amount"], 180000
        )

    def test_09_combined_filters(self):
        response = self.client.get(
            "/claims",
            params={
                "patient_id": "P101",
                "status": "Approved"
            }
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 1)
        self.assertEqual(
            data["total_claim_amount"], 25000
        )

    def test_10_pagination(self):
        response = self.client.get(
            "/claims",
            params={
                "page": 2,
                "page_size": 5
            }
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 12)
        self.assertEqual(data["returned_claims"], 5)
        self.assertEqual(data["total_pages"], 3)
        self.assertEqual(data["page"], 2)

        self.assertEqual(
            data["claims"][0]["Claim_ID"],
            "C306"
        )

    def test_11_unknown_patient(self):
        response = self.client.get(
            "/claims",
            params={"patient_id": "P999"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_claims"], 0)
        self.assertEqual(data["claims"], [])

    def test_12_documents_endpoint(self):
        response = self.client.get("/documents")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_documents"], 3)

        filenames = {
            document["filename"]
            for document in data["documents"]
        }

        self.assertEqual(
            filenames,
            {
                "Claim_Guidelines.pdf",
                "Healthcare_FAQ.txt",
                "Insurance_Policy.pdf"
            }
        )

        self.assertTrue(
            all(
                document["indexed"]
                for document in data["documents"]
            )
        )

    def test_13_database_agent(self):
        data = self.ask("Show approved claims")

        self.assertEqual(data["status"], "success")

        answer = data["answer"].replace(",", "")

        self.assertIn("327000", answer)

        self.assertIn(
            "Database Agent",
            data["metadata"]["agents_used"]
        )

        self.assertEqual(
            data["metadata"]["route"],
            "database"
        )

        sources = {
            source["document"]
            for source in data["sources"]
        }

        self.assertIn("Claims.csv", sources)

    def test_14_document_agent(self):
        data = self.ask(
            "What is the waiting period "
            "for pre-existing conditions?"
        )

        self.assertEqual(data["status"], "success")

        self.assertIn(
            "24 months",
            data["answer"].lower()
        )

        self.assertIn(
            "Document Agent",
            data["metadata"]["agents_used"]
        )

        sources = {
            source["document"]
            for source in data["sources"]
        }

        self.assertIn("Insurance_Policy.pdf", sources)

        self.assertTrue(
            any(
                source.get("evidence")
                for source in data["sources"]
            )
        )

        print(
            f"\nDocument response time: "
            f"{data['response_time']:.2f} seconds"
        )

    def test_15_combined_multi_agent(self):
        data = self.ask(
            "Show rejected claims and "
            "their appeal deadline"
        )

        self.assertEqual(data["status"], "success")

        answer = data["answer"].lower().replace(",", "")

        self.assertIn("68000", answer)
        self.assertIn("30 days", answer)

        agents = data["metadata"]["agents_used"]

        self.assertIn("Database Agent", agents)
        self.assertIn("Document Agent", agents)

        self.assertEqual(
            data["metadata"]["subquestion_count"],
            2
        )

        sources = {
            source["document"]
            for source in data["sources"]
        }

        self.assertIn("Claims.csv", sources)
        self.assertIn("Claim_Guidelines.pdf", sources)

        print(
            f"\nMulti-agent response time: "
            f"{data['response_time']:.2f} seconds"
        )

    def test_16_multiple_patients(self):
        data = self.ask(
            "Show patient P101 and P105"
        )

        self.assertEqual(data["status"], "success")

        answer = data["answer"].replace(",", "")

        self.assertIn("P101", answer)
        self.assertIn("P105", answer)
        self.assertIn("70000", answer)
        self.assertIn("180000", answer)

        self.assertEqual(
            data["metadata"]["subquestion_count"],
            2
        )

    def test_17_unsupported_question(self):
        data = self.ask(
            "How do I install Kubernetes?"
        )

        self.assertEqual(
            data["status"],
            "no_information"
        )

        self.assertEqual(data["sources"], [])

        self.assertEqual(
            data["metadata"]["route"],
            "unsupported"
        )

    def test_18_partial_response(self):
        data = self.ask(
            "Show approved claims in March "
            "and what is the appeal deadline?"
        )

        self.assertEqual(
            data["status"],
            "partial_success"
        )

        self.assertIn(
            "30 days",
            data["answer"].lower()
        )

        self.assertEqual(
            data["metadata"]["subquestion_count"],
            2
        )

        self.assertGreaterEqual(
            len(data["sources"]),
            1
        )

    def test_19_empty_question(self):
        response = self.client.post(
            "/ask",
            json={"question": ""}
        )

        self.assertEqual(response.status_code, 422)

    def test_20_whitespace_question(self):
        response = self.client.post(
            "/ask",
            json={"question": "   "}
        )

        self.assertEqual(response.status_code, 422)

    def test_21_missing_question(self):
        response = self.client.post(
            "/ask",
            json={}
        )

        self.assertEqual(response.status_code, 422)

    def test_22_invalid_claim_status(self):
        response = self.client.get(
            "/claims",
            params={"status": "Unknown"}
        )

        self.assertEqual(response.status_code, 422)

    def test_23_invalid_pagination(self):
        response = self.client.get(
            "/claims",
            params={"page": 0}
        )

        self.assertEqual(response.status_code, 422)

    def test_24_unknown_endpoint(self):
        response = self.client.get(
            "/unknown-endpoint"
        )

        self.assertEqual(response.status_code, 404)

    def test_25_invalid_http_method(self):
        response = self.client.get("/ask")

        self.assertEqual(response.status_code, 405)

    def test_26_openapi_schema(self):
        response = self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)

        paths = response.json()["paths"]

        for endpoint in [
            "/",
            "/ask",
            "/claims",
            "/documents",
            "/health"
        ]:
            self.assertIn(endpoint, paths)


if __name__ == "__main__":
    unittest.main(verbosity=2)
