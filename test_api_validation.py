
import unittest

from fastapi.testclient import TestClient

from backend.main import app


class TestAPIValidation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.client = TestClient(app)

        cls.client.__enter__()


    @classmethod
    def tearDownClass(cls):

        cls.client.__exit__(None, None, None)


    def test_01_root_endpoint(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["version"],
            "1.0.0"
        )


    def test_02_valid_question(self):

        response = self.client.post(
            "/ask",
            json={
                "question": "Show approved claims"
            }
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["status"], "success")

        self.assertIn("6 approved claims", result["answer"])

        self.assertIn("327,000", result["answer"])


    def test_03_empty_question(self):

        response = self.client.post(
            "/ask",
            json={"question": ""}
        )

        self.assertEqual(response.status_code, 422)


    def test_04_whitespace_question(self):

        response = self.client.post(
            "/ask",
            json={"question": "   "}
        )

        self.assertEqual(response.status_code, 422)


    def test_05_missing_question(self):

        response = self.client.post(
            "/ask",
            json={}
        )

        self.assertEqual(response.status_code, 422)


    def test_06_invalid_question_type(self):

        response = self.client.post(
            "/ask",
            json={"question": 12345}
        )

        self.assertEqual(response.status_code, 422)


    def test_07_null_question(self):

        response = self.client.post(
            "/ask",
            json={"question": None}
        )

        self.assertEqual(response.status_code, 422)


    def test_08_question_length(self):

        response = self.client.post(
            "/ask",
            json={"question": "a" * 2001}
        )

        self.assertEqual(response.status_code, 422)


    def test_09_unsupported_question(self):

        response = self.client.post(
            "/ask",
            json={
                "question": "How do I install Kubernetes?"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "no_information"
        )

        self.assertEqual(
            response.json()["sources"],
            []
        )


    def test_10_invalid_claim_status(self):

        response = self.client.get(
            "/claims",
            params={"status": "Unknown"}
        )

        self.assertEqual(response.status_code, 422)


    def test_11_invalid_page(self):

        response = self.client.get(
            "/claims",
            params={"page": 0}
        )

        self.assertEqual(response.status_code, 422)


    def test_12_invalid_page_size(self):

        response = self.client.get(
            "/claims",
            params={"page_size": 101}
        )

        self.assertEqual(response.status_code, 422)


    def test_13_invalid_patient_id(self):

        response = self.client.get(
            "/claims",
            params={"patient_id": "ABC"}
        )

        self.assertEqual(response.status_code, 422)


    def test_14_invalid_policy_id(self):

        response = self.client.get(
            "/claims",
            params={"policy_id": "INVALID"}
        )

        self.assertEqual(response.status_code, 422)


    def test_15_unknown_endpoint(self):

        response = self.client.get(
            "/unknown-endpoint"
        )

        self.assertEqual(response.status_code, 404)


    def test_16_invalid_http_method(self):

        response = self.client.get("/ask")

        self.assertEqual(response.status_code, 405)


    def test_17_valid_claim_filter(self):

        response = self.client.get(
            "/claims",
            params={
                "status": "Approved",
                "patient_id": "P101"
            }
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["total_claims"], 1)

        self.assertEqual(
            result["total_claim_amount"],
            25000
        )


    def test_18_unknown_patient(self):

        response = self.client.get(
            "/claims",
            params={"patient_id": "P999"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["total_claims"],
            0
        )


    def test_19_documents_endpoint(self):

        response = self.client.get("/documents")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["total_documents"],
            3
        )


    def test_20_openapi_schema(self):

        response = self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)

        paths = response.json()["paths"]

        for endpoint in [
            "/ask",
            "/claims",
            "/documents",
            "/health"
        ]:

            self.assertIn(endpoint, paths)


def run_tests():

    print("\n" + "=" * 60)
    print("FASTAPI VALIDATION TESTING")
    print("=" * 60)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        TestAPIValidation
    )

    runner = unittest.TextTestRunner(
        verbosity=2
    )

    result = runner.run(suite)

    total = result.testsRun

    failed = len(result.failures)

    errors = len(result.errors)

    skipped = len(result.skipped)

    passed = total - failed - errors - skipped

    print("\n" + "=" * 60)
    print("API VALIDATION TEST SUMMARY")
    print("=" * 60)

    print("Total tests:", total)
    print("Passed tests:", passed)
    print("Failed tests:", failed)
    print("Error tests:", errors)
    print("Skipped tests:", skipped)

    pass_rate = (
        passed / total * 100
        if total else 0
    )

    print(f"Test pass rate: {pass_rate:.2f}%")

    if result.wasSuccessful() and skipped == 0:

        print(
            "\nAll API validation tests passed successfully!"
        )

    else:

        raise SystemExit(1)


if __name__ == "__main__":

    run_tests()
