
import pandas as pd
import streamlit as st

from frontend.config import CLAIM_STATUSES


def render_claims(api_client):

    st.header("📋 Claims Explorer")

    st.caption(
        "Explore and filter synthetic healthcare "
        "insurance claims."
    )

    st.subheader("Filter Claims")

    col1, col2, col3 = st.columns(3)

    with col1:

        status = st.selectbox(
            "Claim Status",
            CLAIM_STATUSES
        )

    with col2:

        patient_id = st.text_input(
            "Patient ID",
            placeholder="P101",
            max_chars=20
        )

    with col3:

        policy_id = st.text_input(
            "Policy ID",
            placeholder="POL201",
            max_chars=20
        )

    page_size = st.selectbox(
        "Records per page",
        [5, 10, 20, 50, 100],
        index=2
    )

    filters = (
        status,
        patient_id.strip().upper(),
        policy_id.strip().upper(),
        page_size
    )

    if "claims_page" not in st.session_state:
        st.session_state.claims_page = 1

    if st.session_state.get("claims_filters") != filters:

        st.session_state.claims_page = 1
        st.session_state.claims_filters = filters

    with st.spinner("Retrieving claims..."):

        response = api_client.get_claims(
            status=status,
            patient_id=patient_id,
            policy_id=policy_id,
            page=st.session_state.claims_page,
            page_size=page_size
        )

    if response.get("status") == "error":

        st.error(
            response.get(
                "message",
                "Unable to retrieve claims."
            )
        )

        return

    total_claims = response.get(
        "total_claims", 0
    )

    total_amount = response.get(
        "total_claim_amount", 0
    )

    returned_claims = response.get(
        "returned_claims", 0
    )

    total_pages = response.get(
        "total_pages", 0
    )

    current_page = response.get("page", 1)

    # Summary metrics

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Claims",
        total_claims
    )

    col2.metric(
        "Total Claim Amount",
        f"₹{total_amount:,.2f}"
    )

    col3.metric(
        "Records Displayed",
        returned_claims
    )

    st.divider()

    claims = response.get("claims") or []

    if not claims:

        st.info(
            "No claims found for the selected filters."
        )

        if current_page > 1:

            if st.button("Return to First Page"):

                st.session_state.claims_page = 1
                st.rerun()

        return

    df = pd.DataFrame(claims)

    st.subheader("Claim Records")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Claim_ID": "Claim ID",
            "Patient_ID": "Patient ID",
            "Policy_ID": "Policy ID",
            "Claim_Amount": st.column_config.NumberColumn(
                "Claim Amount",
                format="₹%.2f"
            ),
            "Claim_Status": "Status",
            "Rejection_Reason": "Rejection Reason",
            "Claim_Date": "Claim Date"
        }
    )

    # Pagination controls

    previous, page_info, next_page = st.columns(
        [1, 2, 1]
    )

    with previous:

        if st.button(
            "⬅ Previous",
            disabled=current_page <= 1,
            use_container_width=True
        ):

            st.session_state.claims_page -= 1
            st.rerun()

    with page_info:

        st.markdown(
            f"**Page {current_page} of {total_pages}**"
        )

    with next_page:

        if st.button(
            "Next ➡",
            disabled=current_page >= total_pages,
            use_container_width=True
        ):

            st.session_state.claims_page += 1
            st.rerun()

    # Download displayed records

    csv_data = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="📥 Download Current Page as CSV",
        data=csv_data,
        file_name=f"claims_page_{current_page}.csv",
        mime="text/csv"
    )

    st.caption(
        "The download contains the records "
        "displayed on the current page."
    )
