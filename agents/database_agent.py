
import json
import re
import time

from pathlib import Path

import pandas as pd

from agents.base_agent import BaseAgent, AgentResponse


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"


class DatabaseAgent(BaseAgent):

    def __init__(self):

        super().__init__("Database Agent")

        print("\nInitializing Database Agent...")

        self.load_data()

        print("Database Agent initialized successfully")

    def load_data(self):

        self.patients = pd.read_csv(
            DATA_DIR / "Patients.csv"
        )

        self.claims = pd.read_csv(
            DATA_DIR / "Claims.csv"
        )

        self.policies = pd.read_csv(
            DATA_DIR / "Insurance_Policies.csv"
        )

        self.patients = self.patients.drop_duplicates()

        self.claims = self.claims.drop_duplicates()

        self.policies = self.policies.drop_duplicates()

        self.claims["Claim_Status"] = (
            self.claims["Claim_Status"]
            .str.strip()
            .str.title()
        )

        self.claims["Claim_Amount"] = pd.to_numeric(
            self.claims["Claim_Amount"],
            errors="raise"
        )

        self.claims["Claim_Date"] = pd.to_datetime(
            self.claims["Claim_Date"],
            errors="raise"
        )

        self.policies["Coverage_Amount"] = pd.to_numeric(
            self.policies["Coverage_Amount"],
            errors="raise"
        )

        self.validate_data()

        self.combined = self.claims.merge(
            self.patients,
            on="Patient_ID",
            how="left",
            validate="many_to_one"
        )

        self.combined = self.combined.merge(
            self.policies,
            on=["Patient_ID", "Policy_ID"],
            how="left",
            validate="many_to_one"
        )

        print(f"Patients loaded: {len(self.patients)}")

        print(f"Claims loaded: {len(self.claims)}")

        print(f"Policies loaded: {len(self.policies)}")

        print(f"Combined records: {len(self.combined)}")

    def validate_data(self):

        if self.patients["Patient_ID"].duplicated().any():

            raise ValueError("Duplicate Patient_ID found")

        if self.claims["Claim_ID"].duplicated().any():

            raise ValueError("Duplicate Claim_ID found")

        if self.policies["Policy_ID"].duplicated().any():

            raise ValueError("Duplicate Policy_ID found")

        if not self.claims["Patient_ID"].isin(
            self.patients["Patient_ID"]
        ).all():

            raise ValueError("Invalid patient reference")

        if not self.policies["Patient_ID"].isin(
            self.patients["Patient_ID"]
        ).all():

            raise ValueError("Invalid policy patient reference")

        valid_pairs = set(
            zip(
                self.policies["Patient_ID"],
                self.policies["Policy_ID"]
            )
        )

        claim_pairs = set(
            zip(
                self.claims["Patient_ID"],
                self.claims["Policy_ID"]
            )
        )

        if not claim_pairs.issubset(valid_pairs):

            raise ValueError("Invalid patient-policy reference")

        valid_statuses = {
            "Approved",
            "Pending",
            "Rejected"
        }

        if not self.claims["Claim_Status"].isin(
            valid_statuses
        ).all():

            raise ValueError("Invalid claim status")

        if self.claims["Claim_Amount"].isna().any():

            raise ValueError("Missing claim amount")

        if (self.claims["Claim_Amount"] < 0).any():

            raise ValueError("Negative claim amount")

        if self.claims["Claim_Date"].isna().any():

            raise ValueError("Missing claim date")

        print("Database validation passed")

    @staticmethod
    def to_records(dataframe):

        return json.loads(
            dataframe.to_json(
                orient="records",
                date_format="iso"
            )
        )

    @staticmethod
    def format_amount(amount):

        return f"INR {amount:,.2f}"

    @staticmethod
    def make_sources(*filenames):

        return [
            {
                "source_type": "csv",
                "document": filename,
                "path": f"data/{filename}"
            }
            for filename in filenames
        ]

    @staticmethod
    def extract_top_n(question, default=5):

        match = re.search(
            r"\btop\s+(\d+)\b",
            question
        )

        if match:

            return max(
                1,
                min(int(match.group(1)), 100)
            )

        if "top five" in question:

            return 5

        if "top three" in question:

            return 3

        if "highest" in question:

            return 1

        return default

    def identify_intent(self, question):

        q = question.lower().strip()

        if re.search(r"\bpol\d+\b", q):

            return "policy_details"

        if re.search(r"\bc\d+\b", q):

            return "claim_details"

        if re.search(r"\bp\d+\b", q):

            return "patient_details"

        if any(
            phrase in q
            for phrase in [
                "without claims",
                "no claims",
                "never submitted",
                "not submitted any claim"
            ]
        ):

            return "patients_without_claims"

        if any(
            phrase in q
            for phrase in [
                "multiple claims",
                "more than one claim",
                "more than 1 claim"
            ]
        ):

            return "multiple_claims"

        if (
            "month" in q
            and any(
                word in q
                for word in [
                    "claim",
                    "trend",
                    "amount"
                ]
            )
        ):

            return "monthly_trends"

        if (
            "patient" in q
            and any(
                word in q
                for word in [
                    "top",
                    "highest",
                    "largest"
                ]
            )
        ):

            return "top_patients"

        if (
            "claim" in q
            and any(
                word in q
                for word in [
                    "highest",
                    "top",
                    "largest",
                    "maximum"
                ]
            )
        ):

            return "highest_claims"

        if (
            "reason" in q
            and any(
                word in q
                for word in [
                    "reject",
                    "rejection"
                ]
            )
        ):

            return "rejection_reasons"

        if any(
            phrase in q
            for phrase in [
                "status summary",
                "status breakdown",
                "claims by status",
                "claim distribution",
                "claim summary"
            ]
        ):

            return "status_summary"

        statuses = [
            status
            for status in [
                "approved",
                "pending",
                "rejected"
            ]
            if re.search(
                rf"\b{status}\b",
                q
            )
        ]

        if len(statuses) > 1:

            return "status_summary"

        if len(statuses) == 1 and "claim" in q:

            return f"{statuses[0]}_claims"

        if any(
            phrase in q
            for phrase in [
                "total claim amount",
                "total amount",
                "sum of claims",
                "total claim value"
            ]
        ):

            return "total_claim_amount"

        if any(
            phrase in q
            for phrase in [
                "total claims",
                "how many claims",
                "number of claims",
                "claim count"
            ]
        ):

            return "total_claims"

        if any(
            phrase in q
            for phrase in [
                "total patients",
                "how many patients",
                "number of patients"
            ]
        ):

            return "total_patients"

        if any(
            phrase in q
            for phrase in [
                "total policies",
                "how many policies",
                "number of policies"
            ]
        ):

            return "total_policies"

        if any(
            phrase in q
            for phrase in [
                "all patients",
                "list patients",
                "show patients"
            ]
        ):

            return "all_patients"

        if any(
            phrase in q
            for phrase in [
                "all policies",
                "list policies",
                "show policies"
            ]
        ):

            return "all_policies"

        if any(
            phrase in q
            for phrase in [
                "all claims",
                "list claims",
                "show claims"
            ]
        ):

            return "all_claims"

        return "unknown"

    def build_response(
        self,
        question,
        answer,
        data,
        filenames,
        intent
    ):

        return self.success_response(
            question=question,
            answer=answer,
            data=data,
            sources=self.make_sources(*filenames),
            metadata={
                "intent": intent,
                "processing_engine": "Pandas",
                "llm_used": False
            }
        )

    def get_patient_details(self, question):

        patient_id = re.search(
            r"\bP\d+\b",
            question,
            re.IGNORECASE
        ).group().upper()

        patient = self.patients[
            self.patients["Patient_ID"] == patient_id
        ]

        if patient.empty:

            return self.fallback_response(
                question,
                f"Patient {patient_id} was not found."
            )

        claims = self.claims[
            self.claims["Patient_ID"] == patient_id
        ]

        policies = self.policies[
            self.policies["Patient_ID"] == patient_id
        ]

        total_amount = float(
            claims["Claim_Amount"].sum()
        )

        patient_name = patient.iloc[0]["Patient_Name"]

        answer = (
            f"{patient_name} ({patient_id}) has "
            f"{len(claims)} claim(s) with a total "
            f"claim amount of "
            f"{self.format_amount(total_amount)} "
            f"and {len(policies)} insurance policy(s)."
        )

        data = {
            "patient": self.to_records(patient)[0],
            "claims": self.to_records(claims),
            "policies": self.to_records(policies),
            "claim_count": len(claims),
            "total_claim_amount": total_amount
        }

        return self.build_response(
            question,
            answer,
            data,
            [
                "Patients.csv",
                "Claims.csv",
                "Insurance_Policies.csv"
            ],
            "patient_details"
        )

    def get_policy_details(self, question):

        policy_id = re.search(
            r"\bPOL\d+\b",
            question,
            re.IGNORECASE
        ).group().upper()

        policy = self.policies[
            self.policies["Policy_ID"] == policy_id
        ]

        if policy.empty:

            return self.fallback_response(
                question,
                f"Policy {policy_id} was not found."
            )

        record = policy.iloc[0]

        answer = (
            f"Policy {policy_id} belongs to "
            f"patient {record['Patient_ID']}. "
            f"The policy type is {record['Policy_Type']}, "
            f"the status is {record['Policy_Status']}, "
            f"and the coverage amount is "
            f"{self.format_amount(record['Coverage_Amount'])}."
        )

        return self.build_response(
            question,
            answer,
            self.to_records(policy),
            ["Insurance_Policies.csv"],
            "policy_details"
        )

    def get_claim_details(self, question):

        claim_id = re.search(
            r"\bC\d+\b",
            question,
            re.IGNORECASE
        ).group().upper()

        claim = self.combined[
            self.combined["Claim_ID"] == claim_id
        ]

        if claim.empty:

            return self.fallback_response(
                question,
                f"Claim {claim_id} was not found."
            )

        record = claim.iloc[0]

        answer = (
            f"Claim {claim_id} belongs to "
            f"patient {record['Patient_ID']}. "
            f"The claim amount is "
            f"{self.format_amount(record['Claim_Amount'])} "
            f"and the status is "
            f"{record['Claim_Status']}."
        )

        if record["Claim_Status"] == "Rejected":

            reason = record["Rejection_Reason"]

            if pd.notna(reason):

                answer += f" Rejection reason: {reason}."

        return self.build_response(
            question,
            answer,
            self.to_records(claim),
            [
                "Patients.csv",
                "Claims.csv",
                "Insurance_Policies.csv"
            ],
            "claim_details"
        )

    def get_claims_by_status(self, question, status):

        filtered = self.claims[
            self.claims["Claim_Status"] == status
        ]

        amount = float(
            filtered["Claim_Amount"].sum()
        )

        answer = (
            f"There are {len(filtered)} "
            f"{status.lower()} claims with a total "
            f"claim amount of "
            f"{self.format_amount(amount)}."
        )

        data = {
            "status": status,
            "claim_count": len(filtered),
            "total_claim_amount": amount,
            "records": self.to_records(filtered)
        }

        return self.build_response(
            question,
            answer,
            data,
            ["Claims.csv"],
            f"{status.lower()}_claims"
        )

    def get_multiple_claims(self, question):

        grouped = (
            self.combined
            .groupby(
                ["Patient_ID", "Patient_Name"],
                as_index=False
            )
            .agg(
                Claim_Count=("Claim_ID", "count"),
                Total_Claim_Amount=("Claim_Amount", "sum")
            )
        )

        result = grouped[
            grouped["Claim_Count"] > 1
        ].sort_values(
            ["Claim_Count", "Patient_ID"],
            ascending=[False, True]
        )

        patient_ids = ", ".join(
            result["Patient_ID"].tolist()
        )

        answer = (
            f"There are {len(result)} patients "
            f"with multiple claims."
        )

        if patient_ids:

            answer += f" Patient IDs: {patient_ids}."

        return self.build_response(
            question,
            answer,
            self.to_records(result),
            ["Patients.csv", "Claims.csv"],
            "multiple_claims"
        )

    def get_patients_without_claims(self, question):

        result = self.patients[
            ~self.patients["Patient_ID"].isin(
                self.claims["Patient_ID"]
            )
        ]

        patient_ids = ", ".join(
            result["Patient_ID"].tolist()
        )

        answer = (
            f"There are {len(result)} patients "
            f"without any claims."
        )

        if patient_ids:

            answer += f" Patient IDs: {patient_ids}."

        return self.build_response(
            question,
            answer,
            self.to_records(result),
            ["Patients.csv", "Claims.csv"],
            "patients_without_claims"
        )

    def get_highest_claims(self, question):

        top_n = self.extract_top_n(question)

        result = self.combined.sort_values(
            "Claim_Amount",
            ascending=False
        ).head(top_n)

        if result.empty:

            return self.fallback_response(
                question,
                "No claim records are available."
            )

        highest = result.iloc[0]

        answer = (
            f"The highest-value claim is "
            f"{highest['Claim_ID']} belonging to "
            f"patient {highest['Patient_ID']}, "
            f"with an amount of "
            f"{self.format_amount(highest['Claim_Amount'])}."
        )

        if len(result) > 1:

            answer += (
                f" The top {len(result)} claims "
                f"are included in the results."
            )

        return self.build_response(
            question,
            answer,
            self.to_records(result),
            ["Patients.csv", "Claims.csv"],
            "highest_claims"
        )

    def get_top_patients(self, question):

        top_n = self.extract_top_n(question)

        result = (
            self.combined
            .groupby(
                ["Patient_ID", "Patient_Name"],
                as_index=False
            )
            .agg(
                Claim_Count=("Claim_ID", "count"),
                Total_Claim_Amount=("Claim_Amount", "sum")
            )
            .sort_values(
                "Total_Claim_Amount",
                ascending=False
            )
            .head(top_n)
        )

        if result.empty:

            return self.fallback_response(
                question,
                "No patient claim records are available."
            )

        highest = result.iloc[0]

        answer = (
            f"The top {len(result)} patient(s) "
            f"by total claim amount are available. "
            f"Patient {highest['Patient_ID']} has "
            f"the highest total claim amount of "
            f"{self.format_amount(highest['Total_Claim_Amount'])}."
        )

        return self.build_response(
            question,
            answer,
            self.to_records(result),
            ["Patients.csv", "Claims.csv"],
            "top_patients"
        )

    def get_rejection_reasons(self, question):

        rejected = self.claims[
            self.claims["Claim_Status"] == "Rejected"
        ].copy()

        rejected["Rejection_Reason"] = (
            rejected["Rejection_Reason"]
            .fillna("Not specified")
        )

        result = (
            rejected
            .groupby(
                "Rejection_Reason",
                as_index=False
            )
            .agg(
                Claim_Count=("Claim_ID", "count"),
                Total_Claim_Amount=("Claim_Amount", "sum")
            )
            .sort_values(
                "Claim_Count",
                ascending=False
            )
        )

        reasons = "; ".join(
            f"{row['Rejection_Reason']}: "
            f"{row['Claim_Count']} claim(s)"
            for _, row in result.iterrows()
        )

        answer = (
            f"There are {len(rejected)} rejected claims."
        )

        if reasons:

            answer += f" Rejection reasons: {reasons}."

        data = {
            "summary": self.to_records(result),
            "rejected_claims": self.to_records(rejected)
        }

        return self.build_response(
            question,
            answer,
            data,
            ["Claims.csv"],
            "rejection_reasons"
        )

    def get_status_summary(self, question):

        result = (
            self.claims
            .groupby(
                "Claim_Status",
                as_index=False
            )
            .agg(
                Claim_Count=("Claim_ID", "count"),
                Total_Claim_Amount=("Claim_Amount", "sum")
            )
        )

        summary = "; ".join(
            f"{row['Claim_Status']}: "
            f"{row['Claim_Count']} claims"
            for _, row in result.iterrows()
        )

        answer = (
            f"There are {len(self.claims)} total claims. "
            f"Status breakdown: {summary}."
        )

        return self.build_response(
            question,
            answer,
            self.to_records(result),
            ["Claims.csv"],
            "status_summary"
        )

    def get_monthly_trends(self, question):

        monthly = self.claims.copy()

        monthly["Month"] = (
            monthly["Claim_Date"]
            .dt.to_period("M")
            .astype(str)
        )

        result = (
            monthly
            .groupby("Month", as_index=False)
            .agg(
                Claim_Count=("Claim_ID", "count"),
                Total_Claim_Amount=("Claim_Amount", "sum")
            )
            .sort_values("Month")
        )

        if result.empty:

            return self.fallback_response(
                question,
                "No monthly claim data is available."
            )

        highest = result.loc[
            result["Total_Claim_Amount"].idxmax()
        ]

        answer = (
            f"Monthly claim trends are available "
            f"for {len(result)} months. "
            f"The highest monthly claim amount was "
            f"{self.format_amount(highest['Total_Claim_Amount'])} "
            f"in {highest['Month']}."
        )

        return self.build_response(
            question,
            answer,
            self.to_records(result),
            ["Claims.csv"],
            "monthly_trends"
        )

    def run(self, question: str) -> AgentResponse:

        start_time = time.perf_counter()

        question = question.strip()

        if not question:

            return self.error_response(
                question,
                "Question cannot be empty"
            )

        try:

            intent = self.identify_intent(question)

            handlers = {
                "patient_details": self.get_patient_details,
                "policy_details": self.get_policy_details,
                "claim_details": self.get_claim_details,
                "multiple_claims": self.get_multiple_claims,
                "patients_without_claims":
                    self.get_patients_without_claims,
                "highest_claims": self.get_highest_claims,
                "top_patients": self.get_top_patients,
                "rejection_reasons": self.get_rejection_reasons,
                "status_summary": self.get_status_summary,
                "monthly_trends": self.get_monthly_trends
            }

            if intent in handlers:

                response = handlers[intent](question)

            elif intent in [
                "approved_claims",
                "pending_claims",
                "rejected_claims"
            ]:

                status = intent.split("_")[0].title()

                response = self.get_claims_by_status(
                    question,
                    status
                )

            elif intent == "total_claim_amount":

                total = float(
                    self.claims["Claim_Amount"].sum()
                )

                response = self.build_response(
                    question,
                    f"The total claim amount is "
                    f"{self.format_amount(total)}.",
                    {"total_claim_amount": total},
                    ["Claims.csv"],
                    intent
                )

            elif intent == "total_claims":

                count = len(self.claims)

                response = self.build_response(
                    question,
                    f"There are {count} total claims.",
                    {"claim_count": count},
                    ["Claims.csv"],
                    intent
                )

            elif intent == "total_patients":

                count = len(self.patients)

                response = self.build_response(
                    question,
                    f"There are {count} registered patients.",
                    {"patient_count": count},
                    ["Patients.csv"],
                    intent
                )

            elif intent == "total_policies":

                count = len(self.policies)

                response = self.build_response(
                    question,
                    f"There are {count} insurance policies.",
                    {"policy_count": count},
                    ["Insurance_Policies.csv"],
                    intent
                )

            elif intent in [
                "all_patients",
                "all_policies",
                "all_claims"
            ]:

                datasets = {
                    "all_patients": (
                        self.patients,
                        "Patients.csv"
                    ),
                    "all_policies": (
                        self.policies,
                        "Insurance_Policies.csv"
                    ),
                    "all_claims": (
                        self.claims,
                        "Claims.csv"
                    )
                }

                dataframe, filename = datasets[intent]

                response = self.build_response(
                    question,
                    f"Found {len(dataframe)} records.",
                    self.to_records(dataframe),
                    [filename],
                    intent
                )

            else:

                response = self.fallback_response(
                    question,
                    "The requested information is not "
                    "available through the supported "
                    "healthcare database queries."
                )

            response.metadata["intent"] = intent

            response.metadata["llm_used"] = False

            response.metadata["response_time"] = round(
                time.perf_counter() - start_time,
                4
            )

            return response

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

    print(f"\nAnswer: {response.answer}")

    print(f"\nStatus: {response.status}")

    print("\nSources:")

    if response.sources:

        print(
            json.dumps(
                response.sources,
                indent=4
            )
        )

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


def run_tests(agent):

    test_cases = [
        {
            "question": "How many patients are registered?",
            "status": "success",
            "check": lambda r:
                r.data["patient_count"] == 10
        },
        {
            "question": "How many claims are there?",
            "status": "success",
            "check": lambda r:
                r.data["claim_count"] == 12
        },
        {
            "question": "How many approved claims are there?",
            "status": "success",
            "check": lambda r:
                r.data["claim_count"] == 6
                and r.data["total_claim_amount"] == 327000
        },
        {
            "question": "Show pending claims",
            "status": "success",
            "check": lambda r:
                r.data["claim_count"] == 3
                and r.data["total_claim_amount"] == 162000
        },
        {
            "question": "Show rejected claims",
            "status": "success",
            "check": lambda r:
                r.data["claim_count"] == 3
                and r.data["total_claim_amount"] == 68000
        },
        {
            "question": "What is the total claim amount?",
            "status": "success",
            "check": lambda r:
                r.data["total_claim_amount"] == 557000
        },
        {
            "question": "Show patients with multiple claims",
            "status": "success",
            "check": lambda r:
                len(r.data) == 4
                and {
                    row["Patient_ID"]
                    for row in r.data
                } == {"P101", "P102", "P105", "P107"}
        },
        {
            "question": "Show patients without claims",
            "status": "success",
            "check": lambda r:
                {
                    row["Patient_ID"]
                    for row in r.data
                } == {"P109", "P110"}
        },
        {
            "question": "What is the highest-value claim?",
            "status": "success",
            "check": lambda r:
                r.data[0]["Claim_ID"] == "C306"
                and r.data[0]["Claim_Amount"] == 120000
        },
        {
            "question": "Show top 5 patients by claim amount",
            "status": "success",
            "check": lambda r:
                len(r.data) == 5
                and r.data[0]["Patient_ID"] == "P105"
                and r.data[0]["Total_Claim_Amount"] == 180000
        },
        {
            "question": "Show rejection reasons",
            "status": "success",
            "check": lambda r:
                sum(
                    row["Claim_Count"]
                    for row in r.data["summary"]
                ) == 3
        },
        {
            "question": "Show monthly claim trends",
            "status": "success",
            "check": lambda r:
                len(r.data) == 4
                and sum(
                    row["Total_Claim_Amount"]
                    for row in r.data
                ) == 557000
        },
        {
            "question": "Show details of patient P101",
            "status": "success",
            "check": lambda r:
                r.data["claim_count"] == 2
                and r.data["total_claim_amount"] == 70000
        },
        {
            "question": "Show policy POL204",
            "status": "success",
            "check": lambda r:
                r.data[0]["Policy_Status"].lower()
                == "expired"
        },
        {
            "question": "Show claim C304",
            "status": "success",
            "check": lambda r:
                r.data[0]["Claim_Status"] == "Rejected"
        },
        {
            "question": "Show claim status summary",
            "status": "success",
            "check": lambda r:
                len(r.data) == 3
                and sum(
                    row["Claim_Count"]
                    for row in r.data
                ) == 12
        },
        {
            "question": "Show patient P999",
            "status": "no_information",
            "check": lambda r:
                not r.sources
        },
        {
            "question": "How do I install Kubernetes?",
            "status": "no_information",
            "check": lambda r:
                not r.sources
        },
        {
            "question": "",
            "status": "error",
            "check": lambda r:
                r.error == "Question cannot be empty"
        }
    ]

    passed = 0

    for number, test in enumerate(
        test_cases,
        start=1
    ):

        print(
            f"\nRunning Database Agent test "
            f"{number}/{len(test_cases)}..."
        )

        try:

            response = agent.run(
                test["question"]
            )

            display_agent_response(response)

            success = (
                response.status == test["status"]
                and test["check"](response)
            )

            if response.status == "success":

                success = (
                    success
                    and bool(response.sources)
                    and response.metadata.get("llm_used")
                    is False
                )

            if success:

                passed += 1

                print("TEST RESULT: PASSED")

            else:

                print("TEST RESULT: REVIEW REQUIRED")

        except Exception as error:

            print(f"TEST ERROR: {error}")

    print("\n" + "=" * 70)

    print("DATABASE AGENT TEST SUMMARY")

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
            "All Database Agent tests "
            "passed successfully!"
        )

    else:

        print(
            "Some Database Agent tests "
            "require further review."
        )


if __name__ == "__main__":

    agent = DatabaseAgent()

    run_tests(agent)
