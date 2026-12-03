
import unittest
from pathlib import Path

import pandas as pd

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parent


class DashboardTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.claims = pd.read_csv(
            ROOT / "data" / "Claims.csv"
        )

        cls.patients = pd.read_csv(
            ROOT / "data" / "Patients.csv"
        )

    def test_01_total_patients(self):

        self.assertEqual(
            len(self.patients), 10
        )

    def test_02_total_claims(self):

        self.assertEqual(
            len(self.claims), 12
        )

    def test_03_total_amount(self):

        self.assertEqual(
            self.claims["Claim_Amount"].sum(),
            557000
        )

    def test_04_approved_claims(self):

        data = self.claims[
            self.claims["Claim_Status"] == "Approved"
        ]

        self.assertEqual(len(data), 6)

        self.assertEqual(
            data["Claim_Amount"].sum(),
            327000
        )

    def test_05_pending_claims(self):

        data = self.claims[
            self.claims["Claim_Status"] == "Pending"
        ]

        self.assertEqual(len(data), 3)

        self.assertEqual(
            data["Claim_Amount"].sum(),
            162000
        )

    def test_06_rejected_claims(self):

        data = self.claims[
            self.claims["Claim_Status"] == "Rejected"
        ]

        self.assertEqual(len(data), 3)

        self.assertEqual(
            data["Claim_Amount"].sum(),
            68000
        )

    def test_07_top_patient(self):

        data = self.claims.groupby(
            "Patient_ID"
        )["Claim_Amount"].sum()

        self.assertEqual(data.idxmax(), "P105")

        self.assertEqual(data.max(), 180000)

    def test_08_top_five_patients(self):

        data = self.claims.groupby(
            "Patient_ID"
        )["Claim_Amount"].sum().nlargest(5)

        self.assertEqual(
            data.index.tolist(),
            ["P105", "P108", "P102", "P101", "P107"]
        )

    def test_09_monthly_amounts(self):

        dates = pd.to_datetime(
            self.claims["Claim_Date"]
        )

        data = self.claims.groupby(
            dates.dt.to_period("M")
        )["Claim_Amount"].sum()

        self.assertEqual(
            data.tolist(),
            [105000, 95000, 202000, 155000]
        )

    def test_10_monthly_counts(self):

        dates = pd.to_datetime(
            self.claims["Claim_Date"]
        )

        data = self.claims.groupby(
            dates.dt.to_period("M")
        ).size()

        self.assertEqual(
            data.tolist(),
            [2, 3, 3, 4]
        )

    def test_11_rejection_reasons(self):

        data = self.claims[
            self.claims["Claim_Status"] == "Rejected"
        ]

        counts = data[
            "Rejection_Reason"
        ].value_counts().to_dict()

        self.assertEqual(
            counts,
            {
                "Missing documents": 2,
                "Expired policy": 1
            }
        )

    def test_12_patients_without_claims(self):

        data = self.patients[
            ~self.patients["Patient_ID"].isin(
                self.claims["Patient_ID"]
            )
        ]

        self.assertEqual(len(data), 2)

    def open_dashboard(self):

        app = AppTest.from_file(
            str(ROOT / "frontend" / "app.py"),
            default_timeout=120
        ).run()

        self.assertFalse(app.exception)

        app.radio(
            key="navigation_page"
        ).set_value(
            "Analytics Dashboard"
        ).run()

        self.assertFalse(app.exception)

        return app

    def test_13_dashboard_navigation(self):

        app = self.open_dashboard()

        headings = [
            item.value
            for item in app.subheader
        ]

        self.assertTrue(
            any(
                "Rejection Analysis" in text
                for text in headings
            )
        )

        self.assertTrue(
            any(
                "Business Insights" in text
                for text in headings
            )
        )

    def test_14_dashboard_metrics(self):

        app = self.open_dashboard()

        metrics = {
            item.label: item.value
            for item in app.metric
        }

        self.assertEqual(
            metrics["Total Claims"], "12"
        )

        self.assertEqual(
            metrics["Highest Claim Patient"],
            "P105"
        )

        self.assertEqual(
            metrics["Rejected Claims"], "3"
        )

    def test_15_dashboard_charts(self):

        app = self.open_dashboard()

        self.assertGreaterEqual(
            len(app.get("plotly_chart")),
            7
        )

    def test_16_sample_claims_filter(self):

        app = self.open_dashboard()

        app.selectbox(
            key="dashboard_claim_status"
        ).set_value("Rejected").run()

        self.assertFalse(app.exception)

        sample = app.dataframe[-1].value

        self.assertEqual(len(sample), 3)

        self.assertTrue(
            (
                sample["Claim_Status"]
                == "Rejected"
            ).all()
        )

    def test_17_download_button(self):

        app = self.open_dashboard()

        self.assertGreaterEqual(
            len(app.get("download_button")),
            1
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
