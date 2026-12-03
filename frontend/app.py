
import sys
from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from frontend.config import (
    APP_TITLE,
    APP_SUBTITLE,
    APP_ICON,
    APP_VERSION,
    CSS_FILE
)

from frontend.api_client import HealthcareAPIClient
from frontend.components.chat import render_chat
from frontend.components.sidebar import render_sidebar
from frontend.components.claims import render_claims
from frontend.components.documents import render_documents
from frontend.components.dashboard import render_dashboard


st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_css():

    if CSS_FILE.exists():

        css = CSS_FILE.read_text(
            encoding="utf-8"
        )

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )


def render_header():

    st.markdown(
        f"""
        <div class="healthcare-header">
            <h1>🏥 {APP_TITLE}</h1>
            <p>{APP_SUBTITLE}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_footer():

    st.markdown(
        f"""
        <div class="healthcare-footer">
            Healthcare Multi-Agent RAG Chatbot
            | Version {APP_VERSION}
            <br>
            Synthetic demonstration data only
        </div>
        """,
        unsafe_allow_html=True
    )


def main():

    load_css()

    api_client = HealthcareAPIClient()

    page = render_sidebar(api_client)

    render_header()

    health = st.session_state.get(
        "api_health"
    ) or {}

    health_status = health.get("status")

    if health_status == "error":

        st.warning(
            "The backend is currently unreachable. "
            "Please verify that FastAPI is running "
            "and refresh the system status."
        )

    elif health_status == "unhealthy":

        st.error(
            "Required backend components are "
            "unavailable. Please check system health."
        )

    elif health_status == "degraded":

        st.warning(
            "Some AI services are unavailable. "
            "Structured claims queries may still work."
        )

    # Page routing

    if page == "Chat Assistant":

        render_chat(api_client)

    elif page == "Claims Explorer":

        render_claims(api_client)

    elif page == "Documents":

        render_documents(api_client)

    elif page == "Analytics Dashboard":
        render_dashboard()

    render_footer()


if __name__ == "__main__":
    main()
