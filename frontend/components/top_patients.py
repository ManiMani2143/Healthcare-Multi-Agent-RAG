import plotly.express as px
import streamlit as st


def render_top_patients_chart(top_patients):

    st.subheader("👥 Top Patient Analysis")

    if top_patients.empty:
        st.info("No patient claims available.")
        return

    patient = top_patients.iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Highest Claim Patient",
        patient["Patient_ID"]
    )

    col2.metric(
        "Highest Patient Claim Amount",
        f'₹{patient["Total_Amount"]:,.2f}'
    )

    col3.metric(
        "Number of Claims",
        int(patient["Claim_Count"])
    )

    fig = px.bar(
        top_patients,
        x="Total_Amount",
        y="Patient_ID",
        orientation="h",
        text="Total_Amount",
        title="Top 5 Patients by Claim Amount",
        color_discrete_sequence=["#16849b"],
        hover_data=["Claim_Count"]
    )

    fig.update_traces(
        texttemplate="₹%{x:,.0f}",
        textposition="outside",
        cliponaxis=False
    )

    fig.update_yaxes(
        categoryorder="total ascending"
    )

    fig.update_layout(
        height=420,
        xaxis_title="Total Claim Amount (₹)",
        yaxis_title="Patient ID"
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key="top_patients_chart"
    )

    st.caption(
        "Ranking includes all claim statuses."
    )

    st.dataframe(
        top_patients,
        hide_index=True,
        use_container_width=True
    )
