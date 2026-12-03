
from datetime import datetime

import streamlit as st

from frontend.config import (
    APP_VERSION,
    NAVIGATION_OPTIONS,
    DISCLAIMER
)


def render_system_health(api_client):

    st.subheader("🩺 System Health")

    if "api_health" not in st.session_state:
        st.session_state.api_health = None

    if "health_checked_at" not in st.session_state:
        st.session_state.health_checked_at = None

    refresh = st.button(
        "🔄 Refresh System Status",
        use_container_width=True
    )

    if (
        refresh
        or st.session_state.api_health is None
    ):

        with st.spinner("Checking system health..."):

            st.session_state.api_health = (
                api_client.get_health()
            )

            st.session_state.health_checked_at = (
                datetime.now().strftime(
                    "%H:%M:%S"
                )
            )

    health = st.session_state.api_health

    status = health.get("status", "error")

    if status == "healthy":

        st.success("🟢 System Healthy")

    elif status == "degraded":

        st.warning("🟡 System Degraded")

    elif status == "unhealthy":

        st.error("🔴 System Unhealthy")

    else:

        st.error("🔴 Backend Offline")

        st.caption(
            health.get(
                "message",
                "Unable to connect to FastAPI."
            )
        )

        return

    components = health.get("components") or {}

    # Backend status

    backend = components.get("backend") or {}

    if backend.get("status") == "healthy":

        st.write("🟢 FastAPI Backend")

    else:

        st.write("🟡 FastAPI Backend")

    # Project files

    files = components.get("project_files") or {}

    if files.get("status") == "healthy":

        st.write("🟢 Project Files")

    else:

        st.write("🔴 Project Files")

        st.caption(
            f"Missing files: "
            f"{files.get('missing_file_count', 0)}"
        )

    # Supervisor Agent

    supervisor = components.get(
        "supervisor_agent"
    ) or {}

    if supervisor.get("status") == "initialized":

        st.write("🟢 Supervisor Agent")

    else:

        st.write("🟡 Supervisor Agent")

    # Documents

    documents = components.get("documents") or {}

    if documents.get("status") == "healthy":

        st.write("🟢 Healthcare Documents")

    else:

        st.write("🔴 Healthcare Documents")

    # Ollama

    ollama = components.get("ollama") or {}

    if ollama.get("server_available"):

        st.write("🟢 Ollama Server")

    else:

        st.write("🔴 Ollama Server")

    if ollama.get("model_available"):

        st.write("🟢 LLM Model Available")

    else:

        st.write("🔴 LLM Model Unavailable")

    st.caption(
        f"Model: {ollama.get('model', 'Unknown')}"
    )

    st.caption(
        "Last checked: "
        + str(st.session_state.health_checked_at)
    )

    if status == "degraded":

        st.warning(
            "Some AI features may be unavailable. "
            "Claims data may still be accessible."
        )

    with st.expander("View Health Details"):

        st.json(health)


def render_sidebar(api_client):

    with st.sidebar:

        st.title("🏥 Healthcare AI")

        st.caption("Multi-Agent RAG System")

        st.divider()

        st.subheader("Navigation")

        page = st.radio(
            "Select a page",
            NAVIGATION_OPTIONS,
            label_visibility="collapsed",
            key="navigation_page"
        )

        st.divider()

        render_system_health(api_client)

        st.divider()

        st.subheader("Application Information")

        st.write(f"Version: {APP_VERSION}")

        st.caption(
            "FastAPI | Streamlit | FAISS | Qwen"
        )

        st.warning(DISCLAIMER)

    return page
