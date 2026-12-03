
from pathlib import Path
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4

BASE = Path(__file__).resolve().parent
DOCS = BASE / "documents"

DOCS.mkdir(exist_ok=True)

styles = getSampleStyleSheet()


def create_pdf(filename, title, sections):

    pdf = SimpleDocTemplate(
        str(DOCS / filename),
        pagesize=A4
    )

    content = [
        Paragraph(title, styles["Title"]),
        Spacer(1, 12),
        Paragraph(
            "Synthetic document for demonstration only.",
            styles["Normal"]
        ),
        Spacer(1, 15)
    ]

    for heading, description in sections:

        content.append(
            Paragraph(heading, styles["Heading2"])
        )

        content.append(
            Paragraph(description, styles["Normal"])
        )

        content.append(Spacer(1, 12))

    pdf.build(content)

    print(f"Created: {filename}")


# Document 1: Insurance Policy

policy_sections = [

    (
        "Policy Coverage",
        "The mock healthcare insurance policy covers "
        "eligible hospitalization, surgery, diagnostic "
        "tests and approved medical treatments, subject "
        "to individual policy coverage limits."
    ),

    (
        "Policy Eligibility",
        "The patient must have an active insurance policy "
        "on the date of treatment. Expired policies are "
        "not eligible for coverage."
    ),

    (
        "Waiting Period",
        "For this demonstration policy, a waiting period "
        "of 30 days applies to non-emergency illnesses."
    ),

    (
        "Pre-existing Conditions",
        "Pre-existing conditions are eligible after "
        "a waiting period of 24 months under this "
        "mock insurance policy."
    ),

    (
        "Policy Exclusions",
        "Cosmetic surgery, non-medical expenses and "
        "unapproved treatments are excluded unless "
        "specifically covered by the policy."
    ),

    (
        "Cashless Treatment",
        "Cashless treatment is available at approved "
        "network hospitals, subject to insurer authorization."
    )
]

create_pdf(
    "Insurance_Policy.pdf",
    "Healthcare Insurance Policy",
    policy_sections
)


# Document 2: Claim Guidelines

claim_sections = [

    (
        "Claim Submission Process",
        "Patients must submit a completed claim form, "
        "insurance policy details, hospital bills, "
        "medical reports and discharge summary."
    ),

    (
        "Claim Submission Deadline",
        "Under this demonstration policy, reimbursement "
        "claims must be submitted within 30 days "
        "after hospital discharge."
    ),

    (
        "Claim Approval",
        "Claims are approved when the insurance policy "
        "is active, required documents are available "
        "and the treatment is eligible for coverage."
    ),

    (
        "Pending Claims",
        "A claim remains pending when additional "
        "verification, documentation or authorization "
        "is required."
    ),

    (
        "Claim Rejection Reasons",
        "Common rejection reasons include missing "
        "documents, expired insurance policies, "
        "excluded treatments and invalid claim details."
    ),

    (
        "Claim Processing Time",
        "The target processing time for complete claims "
        "in this demonstration is 7 to 15 working days."
    ),

    (
        "Claim Appeal Process",
        "Patients can request a review of rejected claims "
        "by submitting supporting documents within "
        "30 days of the rejection notification."
    )
]

create_pdf(
    "Claim_Guidelines.pdf",
    "Healthcare Claim Processing Guidelines",
    claim_sections
)


# Document 3: Healthcare FAQ

faq_content = """
HEALTHCARE INSURANCE FAQ

Synthetic document for demonstration only.

Question: What is an approved claim?
Answer: An approved claim is a claim accepted
by the insurer after successful verification.

Question: What is a pending claim?
Answer: A pending claim requires additional
verification or supporting documents.

Question: Why are claims rejected?
Answer: Claims may be rejected because of missing
documents, expired policies or excluded treatments.

Question: What documents are required?
Answer: Claim form, insurance policy details,
hospital bills, medical reports and discharge summary.

Question: What is cashless hospitalization?
Answer: Eligible hospital expenses are settled
directly with an approved network hospital,
subject to insurer authorization.

Question: Can an expired policy be used?
Answer: No. The policy must be active on the
date of treatment.

Question: Can a rejected claim be reviewed?
Answer: Yes. Supporting documents can be
submitted through the claim appeal process.

Question: What is the claim processing time?
Answer: The demonstration target is 7 to 15
working days for complete claims.
"""

(DOCS / "Healthcare_FAQ.txt").write_text(
    faq_content,
    encoding="utf-8"
)

print("Created: Healthcare_FAQ.txt")

print("\nAll healthcare documents generated successfully!")
