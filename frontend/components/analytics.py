
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = BASE_DIR / "processed"

CLAIMS_FILE = PROCESSED_DIR / "combined_claims.csv"
PATIENTS_FILE = DATA_DIR / "Patients.csv"

VALID_STATUSES = [
    "Approved",
    "Pending",
    "Rejected"
]


def load_analytics_data():

    if not CLAIMS_FILE.exists():
        raise FileNotFoundError(
            f"Claims file not found: {CLAIMS_FILE}"
        )

    if not PATIENTS_FILE.exists():
        raise FileNotFoundError(
            f"Patients file not found: {PATIENTS_FILE}"
        )

    claims = pd.read_csv(CLAIMS_FILE)
    patients = pd.read_csv(PATIENTS_FILE)

    required_columns = {
        "Claim_ID",
        "Patient_ID",
        "Claim_Amount",
        "Claim_Status",
        "Claim_Date",
        "Rejection_Reason"
    }

    missing_columns = (
        required_columns - set(claims.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    claims = claims.drop_duplicates().copy()

    if claims["Claim_ID"].duplicated().any():
        raise ValueError("Duplicate claim IDs found")

    claims["Claim_Amount"] = pd.to_numeric(
        claims["Claim_Amount"],
        errors="raise"
    )

    claims["Claim_Date"] = pd.to_datetime(
        claims["Claim_Date"],
        errors="raise"
    )

    claims["Claim_Status"] = (
        claims["Claim_Status"]
        .astype(str)
        .str.strip()
        .str.title()
    )

    claims["Rejection_Reason"] = (
        claims["Rejection_Reason"].fillna("")
    )

    if not claims["Claim_Status"].isin(
        VALID_STATUSES
    ).all():
        raise ValueError("Invalid claim status found")

    if claims["Claim_Amount"].isna().any():
        raise ValueError("Missing claim amount found")

    if claims["Claim_Date"].isna().any():
        raise ValueError("Missing claim date found")

    if (claims["Claim_Amount"] < 0).any():
        raise ValueError("Negative claim amount found")

    if not claims["Patient_ID"].isin(
        patients["Patient_ID"]
    ).all():
        raise ValueError("Unknown patient ID found")

    claims["Month"] = (
        claims["Claim_Date"]
        .dt.to_period("M")
        .astype(str)
    )

    return claims, patients


def calculate_kpis(claims, patients):

    total_claims = len(claims)

    approved = len(
        claims[
            claims["Claim_Status"] == "Approved"
        ]
    )

    pending = len(
        claims[
            claims["Claim_Status"] == "Pending"
        ]
    )

    rejected = len(
        claims[
            claims["Claim_Status"] == "Rejected"
        ]
    )

    total_patients = patients["Patient_ID"].nunique()

    patients_with_claims = (
        claims["Patient_ID"].nunique()
    )

    return {
        "total_patients": total_patients,
        "total_claims": total_claims,
        "total_claim_amount": float(
            claims["Claim_Amount"].sum()
        ),
        "approved_claims": approved,
        "pending_claims": pending,
        "rejected_claims": rejected,
        "approval_rate": (
            approved / total_claims * 100
            if total_claims else 0
        ),
        "rejection_rate": (
            rejected / total_claims * 100
            if total_claims else 0
        ),
        "patients_with_claims": patients_with_claims,
        "patients_without_claims": (
            total_patients - patients_with_claims
        )
    }


def get_status_summary(claims):

    summary = (
        claims.groupby("Claim_Status")
        .agg(
            Claim_Count=("Claim_ID", "count"),
            Total_Amount=("Claim_Amount", "sum")
        )
        .reindex(VALID_STATUSES, fill_value=0)
        .reset_index()
    )

    return summary


def get_top_patients(claims, top_n=5):

    summary = (
        claims.groupby("Patient_ID")
        .agg(
            Claim_Count=("Claim_ID", "count"),
            Total_Amount=("Claim_Amount", "sum")
        )
        .reset_index()
        .sort_values(
            ["Total_Amount", "Patient_ID"],
            ascending=[False, True]
        )
        .head(top_n)
        .reset_index(drop=True)
    )

    return summary


def get_monthly_trends(claims):

    summary = (
        claims.groupby("Month")
        .agg(
            Claim_Count=("Claim_ID", "count"),
            Total_Amount=("Claim_Amount", "sum")
        )
        .reset_index()
        .sort_values("Month")
        .reset_index(drop=True)
    )

    return summary


def get_rejection_summary(claims):

    rejected = claims[
        claims["Claim_Status"] == "Rejected"
    ].copy()

    rejected["Rejection_Reason"] = (
        rejected["Rejection_Reason"]
        .replace("", "Not specified")
    )

    summary = (
        rejected.groupby("Rejection_Reason")
        .agg(
            Claim_Count=("Claim_ID", "count"),
            Total_Amount=("Claim_Amount", "sum")
        )
        .reset_index()
        .sort_values(
            "Claim_Count",
            ascending=False
        )
        .reset_index(drop=True)
    )

    return summary


def get_dashboard_data():

    claims, patients = load_analytics_data()

    return {
        "kpis": calculate_kpis(claims, patients),
        "status_summary": get_status_summary(claims),
        "top_patients": get_top_patients(claims),
        "monthly_trends": get_monthly_trends(claims),
        "rejection_summary": get_rejection_summary(
            claims
        ),
        "claims": claims,
        "patients": patients
    }


def run_analytics_validation():

    print("=" * 65)
    print("HEALTHCARE ANALYTICS DATA VALIDATION")
    print("=" * 65)

    data = get_dashboard_data()

    print("\n1. KPI METRICS")
    print("-" * 65)

    for key, value in data["kpis"].items():
        print(f"{key}: {value}")

    print("\n2. CLAIM STATUS SUMMARY")
    print("-" * 65)
    print(
        data["status_summary"].to_string(index=False)
    )

    print("\n3. TOP 5 PATIENTS")
    print("-" * 65)
    print(
        data["top_patients"].to_string(index=False)
    )

    print("\n4. MONTHLY CLAIM TRENDS")
    print("-" * 65)
    print(
        data["monthly_trends"].to_string(index=False)
    )

    print("\n5. REJECTION SUMMARY")
    print("-" * 65)
    print(
        data["rejection_summary"].to_string(index=False)
    )

    kpis = data["kpis"]

    checks = [
        ("Total patients", kpis["total_patients"] == 10),
        ("Total claims", kpis["total_claims"] == 12),
        (
            "Total claim amount",
            kpis["total_claim_amount"] == 557000
        ),
        ("Approved claims", kpis["approved_claims"] == 6),
        ("Pending claims", kpis["pending_claims"] == 3),
        ("Rejected claims", kpis["rejected_claims"] == 3),
        ("Approval rate", kpis["approval_rate"] == 50),
        ("Rejection rate", kpis["rejection_rate"] == 25),
        (
            "Patients with claims",
            kpis["patients_with_claims"] == 8
        ),
        (
            "Patients without claims",
            kpis["patients_without_claims"] == 2
        ),
        (
            "Status count reconciliation",
            data["status_summary"]["Claim_Count"].sum()
            == kpis["total_claims"]
        ),
        (
            "Status amount reconciliation",
            data["status_summary"]["Total_Amount"].sum()
            == kpis["total_claim_amount"]
        ),
        (
            "Top patient",
            data["top_patients"].iloc[0]["Patient_ID"]
            == "P105"
        ),
        (
            "Highest patient claim amount",
            data["top_patients"].iloc[0]["Total_Amount"]
            == 180000
        ),
        (
            "Monthly count reconciliation",
            data["monthly_trends"]["Claim_Count"].sum()
            == kpis["total_claims"]
        ),
        (
            "Monthly amount reconciliation",
            data["monthly_trends"]["Total_Amount"].sum()
            == kpis["total_claim_amount"]
        ),
        (
            "Rejection count reconciliation",
            data["rejection_summary"]["Claim_Count"].sum()
            == kpis["rejected_claims"]
        ),
        (
            "Rejected claim amount",
            data["rejection_summary"]["Total_Amount"].sum()
            == 68000
        )
    ]

    print("\n6. AUTOMATED VALIDATION")
    print("-" * 65)

    passed = 0

    for name, result in checks:

        if result:
            passed += 1
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name}")

    print("\n" + "=" * 65)
    print(f"Total checks : {len(checks)}")
    print(f"Passed       : {passed}")
    print(f"Failed       : {len(checks) - passed}")
    print("=" * 65)

    if passed != len(checks):
        raise SystemExit(1)

    print("Analytics data preparation completed successfully.")


if __name__ == "__main__":
    run_analytics_validation()
