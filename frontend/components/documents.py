
import pandas as pd
import streamlit as st


def render_documents(api_client):

    st.header("📄 Healthcare Documents")

    st.caption(
        "View healthcare knowledge documents "
        "available to the RAG pipeline."
    )

    with st.spinner("Retrieving documents..."):

        response = api_client.get_documents()

    if response.get("status") == "error":

        st.error(
            response.get(
                "message",
                "Unable to retrieve documents."
            )
        )

        return

    documents = response.get("documents") or []

    total_documents = response.get(
        "total_documents", 0
    )

    indexed_count = sum(
        bool(document.get("indexed"))
        for document in documents
    )

    total_size = sum(
        document.get("size_bytes", 0)
        for document in documents
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Documents",
        total_documents
    )

    col2.metric(
        "Indexed Documents",
        indexed_count
    )

    col3.metric(
        "Total Size",
        f"{total_size / 1024:.2f} KB"
    )

    st.divider()

    if not documents:

        st.info("No healthcare documents found.")

        return

    st.subheader("Document Inventory")

    rows = []

    for document in documents:

        rows.append({
            "Filename": document.get("filename"),
            "File Type": document.get("file_type"),
            "Size (KB)": round(
                document.get("size_bytes", 0) / 1024,
                2
            ),
            "Index Status": (
                "Indexed"
                if document.get("indexed")
                else "Not Indexed"
            )
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Knowledge Base Details")

    for document in documents:

        filename = document.get(
            "filename", "Unknown"
        )

        indexed = document.get("indexed", False)

        icon = "📕" if filename.lower().endswith(
            ".pdf"
        ) else "📄"

        with st.expander(f"{icon} {filename}"):

            st.write(
                "File type:",
                document.get("file_type")
            )

            st.write(
                "File size:",
                document.get("size_bytes"),
                "bytes"
            )

            if indexed:

                st.success(
                    "Available in the RAG index"
                )

            else:

                st.warning(
                    "Document is not indexed"
                )

    st.info(
        "Use the Chat Assistant to ask questions "
        "about these healthcare documents."
    )
