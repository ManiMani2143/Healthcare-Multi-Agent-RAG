
from pathlib import Path
import pandas as pd

# Configure folder paths
BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "processed"

OUT.mkdir(exist_ok=True)

# Load the three datasets
patients = pd.read_csv(DATA / "Patients.csv")
claims = pd.read_csv(DATA / "Claims.csv")
policies = pd.read_csv(DATA / "Insurance_Policies.csv")

print("Datasets loaded successfully!")

# Data cleaning
patients = patients.drop_duplicates()
claims = claims.drop_duplicates()
policies = policies.drop_duplicates()

claims["Claim_Status"] = (
    claims["Claim_Status"].str.strip().str.title()
)

claims["Claim_Amount"] = pd.to_numeric(
    claims["Claim_Amount"], errors="raise"
)

claims["Claim_Date"] = pd.to_datetime(
    claims["Claim_Date"], errors="raise"
)

# Data quality validation
for df, key in [
    (patients, "Patient_ID"),
    (claims, "Claim_ID"),
    (policies, "Policy_ID")
]:
    if df[key].isna().any() or df[key].duplicated().any():
        raise ValueError(f"Invalid primary key: {key}")

if not claims["Claim_Status"].isin(
    ["Approved", "Pending", "Rejected"]
).all():
    raise ValueError("Invalid claim status")

if claims["Claim_Amount"].isna().any() or (
    claims["Claim_Amount"] < 0
).any():
    raise ValueError("Invalid claim amount")

if claims["Claim_Date"].isna().any():
    raise ValueError("Missing claim date")

if not policies["Patient_ID"].isin(
    patients["Patient_ID"]
).all():
    raise ValueError("Unknown patient in policies")

if claims[["Patient_ID", "Policy_ID"]].isna().any().any():
    raise ValueError("Missing relationship keys")

print("Data validation completed!")

# Integrate patients and claims
data = claims.merge(
    patients,
    on="Patient_ID",
    how="left",
    validate="many_to_one",
    indicator=True
)

if (data["_merge"] != "both").any():
    raise ValueError("Unknown patient in claims")

data = data.drop(columns="_merge")

# Integrate insurance policies
data = data.merge(
    policies,
    on=["Patient_ID", "Policy_ID"],
    how="left",
    validate="many_to_one",
    indicator=True
)

if (data["_merge"] != "both").any():
    raise ValueError("Invalid policy mapping")

data = data.drop(columns="_merge")

print("All three datasets merged successfully!")

# ========================================
# ANALYSIS 1: Claim status
# ========================================

approved = data[data["Claim_Status"] == "Approved"]
pending = data[data["Claim_Status"] == "Pending"]
rejected = data[data["Claim_Status"] == "Rejected"]

print("\n1. CLAIM STATUS ANALYSIS")
print("Approved Claims:", len(approved))
print("Pending Claims:", len(pending))
print("Rejected Claims:", len(rejected))

# ========================================
# ANALYSIS 2: Patients with multiple claims
# ========================================

claim_counts = data.groupby(
    "Patient_ID"
)["Claim_ID"].nunique().reset_index(
    name="Total_Claims"
)

multiple_claims = claim_counts[
    claim_counts["Total_Claims"] > 1
]

multiple_claims = multiple_claims.merge(
    patients, on="Patient_ID"
)

print("\n2. PATIENTS WITH MULTIPLE CLAIMS")
print(multiple_claims.to_string(index=False))

# ========================================
# ANALYSIS 3: Highest-value claims
# ========================================

highest_claims = data.nlargest(5, "Claim_Amount")

print("\n3. TOP 5 HIGHEST VALUE CLAIMS")

print(highest_claims[
    ["Claim_ID", "Patient_ID",
     "Claim_Amount", "Claim_Status"]
].to_string(index=False))

# ========================================
# ANALYSIS 4: Rejection reasons
# ========================================

rejection_reasons = rejected[
    ["Claim_ID", "Patient_ID", "Patient_Name",
     "Claim_Amount", "Rejection_Reason"]
]

print("\n4. REJECTED CLAIMS WITH REASONS")
print(rejection_reasons.to_string(index=False))

# ========================================
# ANALYSIS 5: Patients without claims
# ========================================

no_claims = patients[
    ~patients["Patient_ID"].isin(claims["Patient_ID"])
]

print("\n5. PATIENTS WITHOUT CLAIMS")
print(no_claims.to_string(index=False))

# ========================================
# ANALYSIS 6: Business insights
# ========================================

status_summary = data.groupby("Claim_Status").agg(
    Total_Claims=("Claim_ID", "count"),
    Total_Amount=("Claim_Amount", "sum")
).reset_index()

top_patients = data.groupby(
    ["Patient_ID", "Patient_Name"],
    as_index=False
)["Claim_Amount"].sum().nlargest(5, "Claim_Amount")

monthly_trends = data.assign(
    Month=data["Claim_Date"].dt.to_period("M").astype(str)
).groupby("Month").agg(
    Total_Claims=("Claim_ID", "count"),
    Total_Amount=("Claim_Amount", "sum")
).reset_index()

rejection_summary = rejected[
    "Rejection_Reason"
].fillna("Not recorded").value_counts().reset_index()

rejection_summary.columns = [
    "Rejection_Reason", "Total_Claims"
]

print("\n6. BUSINESS INSIGHTS")
print("Total Patients:", len(patients))
print("Total Claims:", len(claims))
print("Total Policies:", len(policies))
print("Total Claim Amount:", claims["Claim_Amount"].sum())
print("Patients Without Claims:", len(no_claims))

if len(claims) > 0:
    print("Approval Rate:", round(
        len(approved) / len(claims) * 100, 2
    ), "%")

    print("Rejection Rate:", round(
        len(rejected) / len(claims) * 100, 2
    ), "%")

print("\nClaim Status Summary:")
print(status_summary.to_string(index=False))

print("\nTop 5 Patients:")
print(top_patients.to_string(index=False))

print("\nMonthly Claim Trends:")
print(monthly_trends.to_string(index=False))

print("\nRejection Summary:")
print(rejection_summary.to_string(index=False))

# ========================================
# SAVE ALL PROCESSED REPORTS
# ========================================

reports = {
    "combined_claims": data,
    "approved_claims": approved,
    "pending_claims": pending,
    "rejected_claims": rejected,
    "multiple_claims": multiple_claims,
    "highest_value_claims": highest_claims,
    "rejection_reasons": rejection_reasons,
    "patients_without_claims": no_claims,
    "status_summary": status_summary,
    "top_patients": top_patients,
    "monthly_trends": monthly_trends,
    "rejection_summary": rejection_summary
}

for name, df in reports.items():
    df.to_csv(OUT / f"{name}.csv", index=False)

print("\nAll 12 reports generated successfully!")
print("TASK 1 COMPLETED SUCCESSFULLY!")
