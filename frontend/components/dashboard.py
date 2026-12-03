
import streamlit as st

from frontend.components.analytics import get_dashboard_data
from frontend.components.charts import render_claim_status_charts
from frontend.components.top_patients import render_top_patients_chart
from frontend.components.monthly_trends import render_monthly_trends
from frontend.components.rejection_analysis import render_rejection_and_insights


def format_currency(amount):

    return f"₹{amount:,.2f}"


def render_kpi_metrics(kpis):

    st.subheader("📊 Healthcare Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            label="Total Patients",
            value=kpis["total_patients"]
        )

    with col2:

        st.metric(
            label="Total Claims",
            value=kpis["total_claims"]
        )

    with col3:

        st.metric(
            label="Total Claim Amount",
            value=format_currency(
                kpis["total_claim_amount"]
            )
        )

    with col4:

        st.metric(
            label="Approval Rate",
            value=f'{kpis["approval_rate"]:.1f}%'
        )

    st.divider()

    st.subheader("📋 Claim Status Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            label="Approved Claims",
            value=kpis["approved_claims"]
        )

    with col2:

        st.metric(
            label="Pending Claims",
            value=kpis["pending_claims"]
        )

    with col3:

        st.metric(
            label="Rejected Claims",
            value=kpis["rejected_claims"]
        )

    with col4:

        st.metric(
            label="Rejection Rate",
            value=f'{kpis["rejection_rate"]:.1f}%'
        )

    st.divider()

    st.subheader("👥 Patient Overview")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            label="Patients With Claims",
            value=kpis["patients_with_claims"]
        )

    with col2:

        st.metric(
            label="Patients Without Claims",
            value=kpis["patients_without_claims"]
        )


def render_dashboard():

    st.header("📊 Healthcare Analytics Dashboard")

    st.caption(
        "Monitor healthcare insurance claims, "
        "patient activity and business performance."
    )

    st.caption(
        "Data source: Processed synthetic healthcare data"
    )

    try:

        with st.spinner("Loading healthcare analytics..."):

            data = get_dashboard_data()

        render_kpi_metrics(data["kpis"])

        st.divider()

        render_claim_status_charts(
            data["status_summary"]
        )
        st.divider()
        render_top_patients_chart(data["top_patients"])
        st.divider()
        render_monthly_trends(data["monthly_trends"])

        st.divider()
        render_rejection_and_insights(data)

        st.divider()

    except FileNotFoundError:

        st.error(
            "Healthcare data files are missing. "
            "Please run Task 1 data processing."
        )

    except ValueError:

        st.error(
            "Healthcare data validation failed. "
            "Please verify the source data."
        )

    except Exception:

        st.error(
            "Unable to load the analytics dashboard. "
            "Please try again."
        )
