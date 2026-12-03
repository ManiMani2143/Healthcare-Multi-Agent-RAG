
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
DATA.mkdir(exist_ok=True)

# Patients dataset
patients = pd.DataFrame([
    ["P101", "Mock Patient 1", 25, "Female", "Chennai"],
    ["P102", "Mock Patient 2", 29, "Male", "Pune"],
    ["P103", "Mock Patient 3", 33, "Female", "Bengaluru"],
    ["P104", "Mock Patient 4", 37, "Male", "Chennai"],
    ["P105", "Mock Patient 5", 41, "Female", "Pune"],
    ["P106", "Mock Patient 6", 45, "Male", "Bengaluru"],
    ["P107", "Mock Patient 7", 49, "Female", "Chennai"],
    ["P108", "Mock Patient 8", 53, "Male", "Pune"],
    ["P109", "Mock Patient 9", 57, "Female", "Bengaluru"],
    ["P110", "Mock Patient 10", 61, "Male", "Chennai"]
], columns=[
    "Patient_ID", "Patient_Name", "Age", "Gender", "City"
])

# Insurance policies dataset
policies = pd.DataFrame([
    ["POL201", "P101", "Individual", 100000, "Active"],
    ["POL202", "P102", "Family", 125000, "Active"],
    ["POL203", "P103", "Corporate", 150000, "Active"],
    ["POL204", "P104", "Individual", 175000, "Expired"],
    ["POL205", "P105", "Family", 200000, "Active"],
    ["POL206", "P106", "Corporate", 225000, "Active"],
    ["POL207", "P107", "Individual", 250000, "Active"],
    ["POL208", "P108", "Family", 275000, "Active"],
    ["POL209", "P109", "Corporate", 300000, "Active"],
    ["POL210", "P110", "Individual", 325000, "Active"]
], columns=[
    "Policy_ID", "Patient_ID", "Policy_Type",
    "Coverage_Amount", "Policy_Status"
])

# Claims dataset
claims = pd.DataFrame([
    ["C301", "P101", "POL201", 25000, "Approved", "", "2026-01-05"],
    ["C302", "P101", "POL201", 45000, "Pending", "", "2026-02-10"],
    ["C303", "P102", "POL202", 80000, "Approved", "", "2026-01-15"],
    ["C304", "P103", "POL203", 15000, "Rejected", "Missing documents", "2026-02-12"],
    ["C305", "P104", "POL204", 35000, "Rejected", "Expired policy", "2026-02-18"],
    ["C306", "P105", "POL205", 120000, "Approved", "", "2026-03-01"],
    ["C307", "P105", "POL205", 60000, "Approved", "", "2026-03-15"],
    ["C308", "P106", "POL206", 22000, "Pending", "", "2026-03-20"],
    ["C309", "P107", "POL207", 18000, "Rejected", "Missing documents", "2026-04-01"],
    ["C310", "P107", "POL207", 32000, "Approved", "", "2026-04-05"],
    ["C311", "P108", "POL208", 95000, "Pending", "", "2026-04-12"],
    ["C312", "P102", "POL202", 10000, "Approved", "", "2026-04-20"]
], columns=[
    "Claim_ID", "Patient_ID", "Policy_ID",
    "Claim_Amount", "Claim_Status",
    "Rejection_Reason", "Claim_Date"
])

# Save CSV files
patients.to_csv(DATA / "Patients.csv", index=False)
claims.to_csv(DATA / "Claims.csv", index=False)
policies.to_csv(DATA / "Insurance_Policies.csv", index=False)

print("Datasets generated successfully!")
print("Total Patients:", len(patients))
print("Total Claims:", len(claims))
print("Total Policies:", len(policies))
