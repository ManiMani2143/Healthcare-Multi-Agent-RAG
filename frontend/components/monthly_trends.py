
import pandas as pd
import plotly.express as px
import streamlit as st


def render_monthly_trends(monthly_trends):

    st.subheader("📅 Monthly Claim Trends")

    if monthly_trends.empty:
        st.info("No monthly claim data available.")
        return

    data = monthly_trends.copy()

    data = data.sort_values("Month")

    data["Month_Label"] = pd.to_datetime(
        data["Month"],
        format="%Y-%m"
    ).dt.strftime("%b %Y")

    highest_amount = data.loc[
        data["Total_Amount"].idxmax()
    ]

    highest_volume = data.loc[
        data["Claim_Count"].idxmax()
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Highest Claim Amount Month",
        highest_amount["Month_Label"]
    )

    col2.metric(
        "Highest Monthly Claim Amount",
        f'₹{highest_amount["Total_Amount"]:,.2f}'
    )

    col3.metric(
        "Highest Claim Volume Month",
        highest_volume["Month_Label"]
    )

    col1, col2 = st.columns(2)

    with col1:

        amount_chart = px.line(
            data,
            x="Month_Label",
            y="Total_Amount",
            markers=True,
            text="Total_Amount",
            title="Monthly Claim Amount Trend",
            custom_data=["Claim_Count"]
        )

        amount_chart.update_traces(
            line=dict(
                color="#2563eb",
                width=3
            ),
            marker=dict(size=10),
            texttemplate="₹%{y:,.0f}",
            textposition="top center",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Claim Amount: ₹%{y:,.2f}<br>"
                "Claims: %{customdata[0]}"
                "<extra></extra>"
            )
        )

        amount_chart.update_layout(
            height=420,
            xaxis_title="Month",
            yaxis_title="Total Claim Amount (₹)",
            yaxis_tickprefix="₹",
            yaxis_tickformat=",.0f"
        )

        amount_chart.update_yaxes(
            range=[
                0,
                max(data["Total_Amount"].max() * 1.2, 1)
            ]
        )

        st.plotly_chart(
            amount_chart,
            use_container_width=True,
            key="monthly_amount_chart"
        )

    with col2:

        volume_chart = px.bar(
            data,
            x="Month_Label",
            y="Claim_Count",
            text="Claim_Count",
            title="Monthly Claim Volume",
            color_discrete_sequence=["#16849b"],
            custom_data=["Total_Amount"]
        )

        volume_chart.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Number of Claims: %{y}<br>"
                "Claim Amount: ₹%{customdata[0]:,.2f}"
                "<extra></extra>"
            )
        )

        volume_chart.update_layout(
            height=420,
            xaxis_title="Month",
            yaxis_title="Number of Claims"
        )

        volume_chart.update_yaxes(
            dtick=1,
            range=[
                0,
                max(data["Claim_Count"].max() * 1.25, 1)
            ]
        )

        st.plotly_chart(
            volume_chart,
            use_container_width=True,
            key="monthly_volume_chart"
        )

    st.caption(
        "Monthly trends are calculated using claim dates "
        "and include all claim statuses."
    )

    st.subheader("Monthly Claim Summary")

    st.dataframe(
        data[
            [
                "Month_Label",
                "Claim_Count",
                "Total_Amount"
            ]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "Month_Label": "Month",
            "Claim_Count": "Number of Claims",
            "Total_Amount": st.column_config.NumberColumn(
                "Total Claim Amount",
                format="₹%.2f"
            )
        }
    )
