
import plotly.express as px
import streamlit as st


STATUS_COLORS = {
    "Approved": "#16a34a",
    "Pending": "#f59e0b",
    "Rejected": "#dc2626"
}


def create_status_pie_chart(status_summary):

    fig = px.pie(
        status_summary,
        names="Claim_Status",
        values="Claim_Count",
        color="Claim_Status",
        color_discrete_map=STATUS_COLORS,
        hole=0.45,
        title="Claim Status Distribution",
        custom_data=["Total_Amount"]
    )

    fig.update_traces(
        textposition="inside",
        textinfo="label+percent",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Claims: %{value}<br>"
            "Percentage: %{percent}<br>"
            "Total Amount: ₹%{customdata[0]:,.2f}"
            "<extra></extra>"
        )
    )

    total_claims = int(
        status_summary["Claim_Count"].sum()
    )

    fig.add_annotation(
        text=f"<b>{total_claims}</b><br>Total Claims",
        x=0.5,
        y=0.5,
        showarrow=False,
        font_size=18
    )

    fig.update_layout(
        height=420,
        showlegend=True,
        legend=dict(
            orientation="h",
            y=-0.1,
            x=0.5,
            xanchor="center"
        ),
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=50
        )
    )

    return fig


def create_status_amount_chart(status_summary):

    fig = px.bar(
        status_summary,
        x="Claim_Status",
        y="Total_Amount",
        color="Claim_Status",
        color_discrete_map=STATUS_COLORS,
        text="Total_Amount",
        title="Claim Amount by Status",
        custom_data=["Claim_Count"],
        category_orders={
            "Claim_Status": [
                "Approved",
                "Pending",
                "Rejected"
            ]
        }
    )

    fig.update_traces(
        texttemplate="₹%{y:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Claim Amount: ₹%{y:,.2f}<br>"
            "Number of Claims: %{customdata[0]}"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        height=420,
        showlegend=False,
        xaxis_title="Claim Status",
        yaxis_title="Total Claim Amount (₹)",
        yaxis_tickprefix="₹",
        yaxis_tickformat=",.0f",
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=40
        )
    )

    max_amount = status_summary["Total_Amount"].max()

    fig.update_yaxes(
        range=[0, max(max_amount * 1.2, 1)]
    )

    return fig


def render_claim_status_charts(status_summary):

    st.subheader("📈 Claim Status Analysis")

    if status_summary["Claim_Count"].sum() == 0:

        st.info("No claims available for analysis.")
        return

    col1, col2 = st.columns(2)

    with col1:

        pie_chart = create_status_pie_chart(
            status_summary
        )

        st.plotly_chart(
            pie_chart,
            use_container_width=True,
            key="claim_status_pie"
        )

    with col2:

        amount_chart = create_status_amount_chart(
            status_summary
        )

        st.plotly_chart(
            amount_chart,
            use_container_width=True,
            key="claim_status_amount"
        )

    st.caption(
        "Hover over the charts to view claim counts, "
        "percentages and total claim amounts."
    )
