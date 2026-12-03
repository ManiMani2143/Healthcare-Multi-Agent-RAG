
import json
from datetime import datetime, timezone

import streamlit as st

from frontend.config import (
    WELCOME_MESSAGE,
    MAX_QUESTION_LENGTH,
    SUGGESTED_QUESTIONS
)


def initialize_chat_state():

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None


def clear_chat_history():

    st.session_state.messages = []
    st.session_state.pending_question = None


def select_question(question):

    st.session_state.pending_question = question


def get_chat_statistics():

    responses = [
        message["response"]
        for message in st.session_state.messages
        if message["role"] == "assistant"
    ]

    return {
        "total": len(responses),
        "successful": sum(
            r.get("status") == "success"
            for r in responses
        ),
        "partial": sum(
            r.get("status") == "partial_success"
            for r in responses
        ),
        "no_information": sum(
            r.get("status") == "no_information"
            for r in responses
        ),
        "errors": sum(
            r.get("status") == "error"
            for r in responses
        )
    }


def render_chat_sidebar():

    initialize_chat_state()

    with st.sidebar:

        st.divider()

        st.subheader("📊 Chat Statistics")

        stats = get_chat_statistics()

        col1, col2 = st.columns(2)

        col1.metric("Questions", stats["total"])
        col2.metric("Successful", stats["successful"])

        st.caption(
            f"Partial: {stats['partial']} | "
            f"No information: {stats['no_information']} | "
            f"Errors: {stats['errors']}"
        )

        st.divider()

        st.subheader("💡 Suggested Questions")

        for index, question in enumerate(
            SUGGESTED_QUESTIONS
        ):

            st.button(
                question,
                key=f"suggested_question_{index}",
                on_click=select_question,
                args=(question,),
                use_container_width=True
            )

        st.divider()

        st.subheader("Chat History")

        st.button(
            "🗑️ Clear Chat History",
            on_click=clear_chat_history,
            use_container_width=True,
            disabled=not st.session_state.messages
        )

        if st.session_state.messages:

            export_data = {
                "exported_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "statistics": stats,
                "messages": st.session_state.messages
            }

            st.download_button(
                label="📥 Download Chat History",
                data=json.dumps(
                    export_data,
                    indent=2,
                    ensure_ascii=False
                ),
                file_name="healthcare_chat_history.json",
                mime="application/json",
                use_container_width=True
            )


def render_welcome_section():

    st.subheader(
        "Welcome to Healthcare AI Assistant"
    )

    st.write(WELCOME_MESSAGE)

    col1, col2, col3 = st.columns(3)

    with col1:

        st.markdown(
            """
            <div class="info-card">
                <h3>📋 Insurance Claims</h3>
                <p>
                    Explore approved, pending
                    and rejected claims.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:

        st.markdown(
            """
            <div class="info-card">
                <h3>📄 Policy Documents</h3>
                <p>
                    Retrieve policy information
                    and claim guidelines.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col3:

        st.markdown(
            """
            <div class="info-card">
                <h3>🤖 Multi-Agent AI</h3>
                <p>
                    Combine structured data
                    and document-based answers.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )


def render_sources(response):

    sources = response.get("sources") or []

    if not sources:
        return

    with st.expander(
        f"📚 Sources and Evidence ({len(sources)})"
    ):

        for index, source in enumerate(
            sources,
            start=1
        ):

            source_id = source.get(
                "source_id", index
            )

            document = source.get(
                "document", "Unknown source"
            )

            st.markdown(
                f"**[{source_id}] {document}**"
            )

            source_type = source.get("source_type")
            page = source.get("page")
            chunk_id = source.get("chunk_id")
            similarity = source.get("similarity_score")
            agents = source.get("agents") or []
            evidence = source.get("evidence") or []

            if source_type:
                st.caption(
                    f"Source type: {source_type}"
                )

            if page is not None:
                st.caption(f"Page: {page}")

            if chunk_id:
                st.caption(f"Chunk ID: {chunk_id}")

            if isinstance(similarity, (int, float)):

                st.caption(
                    f"Cosine similarity: "
                    f"{similarity:.4f}"
                )

                st.progress(
                    max(0.0, min(1.0, float(similarity)))
                )

            if agents:
                st.caption(
                    "Retrieved by: "
                    + ", ".join(agents)
                )

            if evidence:

                st.markdown("**Supporting evidence**")

                for quote in evidence:
                    st.text(quote)

            if index < len(sources):
                st.divider()


def render_agent_details(response):

    metadata = response.get("metadata") or {}

    agents = metadata.get("agents_used") or []

    route = metadata.get("route")

    routing_method = metadata.get("routing_method")

    subquestion_count = metadata.get(
        "subquestion_count"
    )

    execution_details = metadata.get(
        "execution_details"
    )

    if not metadata:
        return

    with st.expander("🤖 Agent Execution Details"):

        st.write(
            "Supervisor:",
            response.get("agent_name", "Unknown")
        )

        if agents:

            st.markdown("**Agents used**")

            for agent in agents:
                st.write(f"✓ {agent}")

        if route:
            st.write(f"Selected route: {route}")

        if routing_method:
            st.write(
                f"Routing method: {routing_method}"
            )

        if subquestion_count is not None:
            st.write(
                f"Subquestions: {subquestion_count}"
            )

        if "query_decomposition_used" in metadata:

            st.write(
                "Query decomposition:",
                metadata["query_decomposition_used"]
            )

        if execution_details:

            st.markdown("**Execution details**")

            st.json(execution_details)

        st.markdown("**Complete execution metadata**")

        st.json(metadata)


def render_response(response):

    status = response.get("status", "error")

    if status == "success":

        st.markdown(
            response.get(
                "answer",
                "No answer returned."
            )
        )

    elif status == "partial_success":

        st.warning(
            "Some parts of your question "
            "could not be answered."
        )

        st.markdown(
            response.get("answer", "")
        )

    elif status == "no_information":

        st.info(
            response.get(
                "answer",
                "No relevant information found."
            )
        )

    else:

        st.error(
            response.get("message")
            or response.get("answer")
            or "Unable to process your request."
        )

    # Display source citations and evidence

    render_sources(response)

    # Display multi-agent execution details

    render_agent_details(response)

    # Display response time

    response_time = response.get("response_time")

    if isinstance(response_time, (int, float)):

        if 0 <= response_time < 0.01:

            st.caption(
                f"Response time: "
                f"{response_time * 1000:.2f} ms"
            )

        else:

            st.caption(
                f"Response time: "
                f"{response_time:.2f} seconds"
            )


def render_chat(api_client):

    initialize_chat_state()

    render_chat_sidebar()

    st.header("💬 Healthcare Chat Assistant")

    st.caption(
        "Ask questions about insurance claims, "
        "patient records and policy documents."
    )

    if not st.session_state.messages:
        render_welcome_section()

    # Display previous messages

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            if message["role"] == "assistant":

                render_response(
                    message["response"]
                )

            else:

                st.markdown(message["content"])

    # Accept typed questions

    typed_question = st.chat_input(
        "Ask a healthcare insurance question...",
        max_chars=MAX_QUESTION_LENGTH
    )

    # Accept suggested questions

    suggested_question = (
        st.session_state.pending_question
    )

    st.session_state.pending_question = None

    question = (
        typed_question or suggested_question
    )

    if not question:
        return

    question = question.strip()

    if not question:

        st.warning(
            "Please enter a valid question."
        )

        return

    # Save user message

    st.session_state.messages.append({
        "role": "user",
        "content": question,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    })

    with st.chat_message("user"):

        st.markdown(question)

    # Call backend

    with st.chat_message("assistant"):

        with st.spinner(
            "Healthcare agents are processing "
            "your question..."
        ):

            response = api_client.ask(question)

        render_response(response)

    # Save assistant response

    st.session_state.messages.append({
        "role": "assistant",
        "response": response,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    })

    st.rerun()
