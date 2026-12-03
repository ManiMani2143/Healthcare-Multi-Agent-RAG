
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parents[2]


def render_rejection_and_insights(data):

    claims = pd.read_csv(
        BASE_DIR / "data" / "Claims.csv"
    )

    claims = claims.drop_duplicates(
        subset=["Claim_ID"]
    )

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
        .str.strip()
        .str.title()
    )

    rejected = claims[
        claims["Claim_Status"] == "Rejected"
    ].copy()

    pending = claims[
        claims["Claim_Status"] == "Pending"
    ]

    approved = claims[
        claims["Claim_Status"] == "Approved"
    ]

    total = len(claims)

    rejection_rate = (
        len(rejected) / total * 100
        if total else 0
    )

    approval_rate = (
        len(approved) / total * 100
        if total else 0
    )

    st.subheader("❌ Rejection Analysis")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Rejected Claims",
        len(rejected)
    )

    c2.metric(
        "Rejected Claim Amount",
        f'₹{rejected["Claim_Amount"].sum():,.2f}'
    )

    c3.metric(
        "Rejection Rate",
        f"{rejection_rate:.1f}%"
    )

    rejected["Rejection_Reason"] = (
        rejected["Rejection_Reason"]
        .fillna("Not specified")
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
    )

    if not summary.empty:

        c1, c2 = st.columns(2)

        with c1:

            fig = px.bar(
                summary,
                x="Rejection_Reason",
                y="Claim_Count",
                text="Claim_Count",
                title="Rejection Reasons",
                color_discrete_sequence=["#dc2626"]
            )

            fig.update_traces(
                textposition="outside"
            )

            fig.update_yaxes(
                dtick=1,
                range=[
                    0,
                    summary["Claim_Count"].max() * 1.4
                ]
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                key="rejection_count_chart"
            )

        with c2:

            fig = px.bar(
                summary,
                x="Rejection_Reason",
                y="Total_Amount",
                text="Total_Amount",
                title="Rejected Claim Amount by Reason",
                color_discrete_sequence=["#f59e0b"]
            )

            fig.update_traces(
                texttemplate="₹%{y:,.0f}",
                textposition="outside"
            )

            fig.update_yaxes(
                tickprefix="₹",
                range=[
                    0,
                    summary["Total_Amount"].max() * 1.4
                ]
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                key="rejection_amount_chart"
            )

        st.dataframe(
            summary,
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No rejected claims available.")

    st.divider()

    # Business insights

    st.subheader("💡 Business Insights")

    st.info(
        f"{approval_rate:.1f}% of submitted "
        "claims are approved."
    )

    if not pending.empty:

        st.warning(
            f"{len(pending)} claims worth "
            f'₹{pending["Claim_Amount"].sum():,.2f} '
            "are pending and may require review."
        )

    if not summary.empty:

        reason = summary.iloc[0]

        percentage = (
            reason["Claim_Count"]
            / len(rejected) * 100
        )

        st.warning(
            f'{reason["Rejection_Reason"]} accounts '
            f"for {percentage:.1f}% of rejected claims."
        )

    if not claims.empty:

        patient_totals = claims.groupby(
            "Patient_ID"
        )["Claim_Amount"].sum()

        st.info(
            f"Patient {patient_totals.idxmax()} "
            "has the highest submitted claim amount "
            f"of ₹{patient_totals.max():,.2f}."
        )

        monthly = claims.groupby(
            claims["Claim_Date"].dt.to_period("M")
        )["Claim_Amount"].sum()

        st.info(
            f"Month {monthly.idxmax()} recorded "
            "the highest submitted claim amount "
            f"of ₹{monthly.max():,.2f}."
        )

    patients = pd.read_csv(
        BASE_DIR / "data" / "Patients.csv"
    )

    without_claims = patients[
        ~patients["Patient_ID"].isin(
            claims["Patient_ID"]
        )
    ]

    st.info(
        f'{without_claims["Patient_ID"].nunique()} '
        "patients have not submitted any claims."
    )

    st.caption(
        "Insights are generated dynamically "
        "using Python and Pandas."
    )

    st.divider()

    # Sample claims

    st.subheader("📋 Sample Healthcare Claims")

    status = st.selectbox(
        "Filter sample claims",
        [
            "All",
            "Approved",
            "Pending",
            "Rejected"
        ],
        key="dashboard_claim_status"
    )

    sample = claims.copy()

    if status != "All":

        sample = sample[
            sample["Claim_Status"] == status
        ].copy()

    sample["Claim_Date"] = (
        sample["Claim_Date"]
        .dt.strftime("%Y-%m-%d")
    )

    st.caption(
        f"Displaying {len(sample)} claim records."
    )

    st.dataframe(
        sample,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Claims Report",
        data=sample.to_csv(index=False),
        file_name="healthcare_analytics_claims.csv",
        mime="text/csv",
        key="dashboard_claims_download"
    )
