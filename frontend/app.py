import os

import requests
import streamlit as st
import streamlit.components.v1 as components


API_BASE_URL = os.getenv(
    "BACKEND_URL",
    "http://kubeai-backend.kubeai-backend.svc.cluster.local:8000",
)

MAX_FILE_SIZE = 20 * 1024 * 1024
ALLOWED_EXTENSIONS = ["pdf", "docx", "txt", "md"]  # Added "md" to the list of allowed extensions

st.set_page_config(
    page_title="KubeAI Enterprise!!!",
    page_icon="🤖",
    layout="wide",
)


# --------------------------------------------------
# FastAPI helper functions
# --------------------------------------------------

def get_backend_data(endpoint):
    """Call a FastAPI GET endpoint."""
    try:
        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            timeout=10,
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        return response.status_code, data

    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def upload_document(uploaded_file):
    """Upload a document to FastAPI."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/documents/upload",
            files={
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    uploaded_file.type or "application/octet-stream",
                )
            },
            timeout=(10, 180),
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        return response.status_code, data

    except requests.RequestException as exc:
        return None, {"error": str(exc)}

  


def ingest_website(url):
    """Ingest a public webpage through the FastAPI backend."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/websites/ingest",
            json={"url": url},
            timeout=(10, 180),
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        return response.status_code, data

    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def delete_document(document_id):
    """Delete document vectors and metadata through FastAPI."""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/api/documents/{document_id}",
            timeout=30,
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        return response.status_code, data

    except requests.RequestException as exc:
        return None, {"error": str(exc)}



def send_chat_message(question, conversation_id=None, top_k=5):
    """Send a question to the RAG Chat API."""
    payload = {
        "question": question,
        "top_k": top_k,
    }

    if conversation_id:
        payload["conversation_id"] = conversation_id

    try:
        response = requests.post(
            f"{API_BASE_URL}/api/chat/",
            json=payload,
            timeout=(10, 180),
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        return response.status_code, data

    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def delete_conversation(conversation_id):
    """Delete a conversation and its messages."""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/api/chat/{conversation_id}",
            timeout=30,
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        return response.status_code, data

    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def display_api_error(status_code, data):
    st.error(f"Backend request failed (HTTP {status_code}).")

    if isinstance(data, dict):
        detail = data.get("detail", data.get("error", data))
    else:
        detail = data

    if isinstance(detail, (dict, list)):
        st.json(detail)
    else:
        st.error(str(detail))

# --------------------------------------------------
# Page header: title (left) and Ingestion / Chat switch (right)
# --------------------------------------------------

if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"

# JavaScript that is installed ONCE in the browser (guarded by a window flag).
# It listens for clicks on the "Chat" button and keeps the cursor in the chat
# box until the page has finished re-rendering, no matter how many times the
# button is clicked. It does not depend on Streamlit re-running any script.
CHAT_FOCUS_JS = """
(function () {
    var w = window;
    if (w.__kubeaiChatFocusInstalled) { return; }
    w.__kubeaiChatFocusInstalled = true;

    var timer = null;

    function stop() {
        if (timer) { clearInterval(timer); timer = null; }
    }

    function isNavChat(target) {
        return target && target.closest && target.closest('.st-key-nav_chat');
    }

    function start() {
        stop();
        var ticks = 0, stable = 0;

        timer = setInterval(function () {
            ticks++;
            var input = document.querySelector(
                '[data-testid="stChatInput"] textarea'
            );

            if (input && input.getClientRects().length > 0) {
                if (document.activeElement !== input) {
                    input.focus({ preventScroll: true });
                    stable = 0;
                } else {
                    stable++;
                }
            }

            // Stop after focus has been steady for ~0.6 s, or after 10 s.
            if ((stable >= 12 && ticks >= 14) || ticks >= 200) { stop(); }
        }, 50);
    }

    document.addEventListener('click', function (e) {
        if (isNavChat(e.target)) { start(); }
    }, true);

    // If the user clicks anywhere else, stop pulling focus back.
    document.addEventListener('mousedown', function (e) {
        if (!isNavChat(e.target)) { stop(); }
    }, true);
})();
"""


def install_chat_focus_helper():
    """Install the Chat-button focus listener (runs once per browser page)."""
    try:
        # Newer Streamlit: runs directly in the main page.
        st.html(f"<script>{CHAT_FOCUS_JS}</script>", unsafe_allow_javascript=True)
    except TypeError:
        # Older Streamlit: inject the script into the parent page from an iframe.
        components.html(
            "<script>(function(){var d=window.parent.document;"
            "var s=d.createElement('script');"
            "s.textContent=" + repr(CHAT_FOCUS_JS) + ";"
            "d.head.appendChild(s);})();</script>",
            height=0,
        )


install_chat_focus_helper()


st.markdown(
    """
    <style>
        /* Larger Ingestion / Chat switch in the top-right corner */
        .st-key-nav_chat button,
        .st-key-nav_ingestion button {
            padding: 0.6rem 1.2rem;
            border-radius: 999px;
        }

        .st-key-nav_chat button p,
        .st-key-nav_ingestion button p {
            font-size: 1.1rem;
            font-weight: 600;
        }

        /* Larger section headings (Chat / Ingestion) */
        .kubeai-section-title {
            font-size: 2.2rem;
            font-weight: 700;
            line-height: 1.2;
            margin: 0.5rem 0 0.25rem 0;
            padding: 0;
        }
        /* Highlight the chat input when it receives focus */
        [data-testid="stChatInput"]:focus-within {
            border: 2px solid #4F8BF9 !important;
            border-radius: 14px !important;
            box-shadow: 0 0 0 3px rgba(79, 139, 249, 0.20) !important;
        }

        /* Make the chat input visually prominent */
        [data-testid="stChatInput"] textarea {
            font-size: 1.05rem !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    title_col, nav_col = st.columns([4, 1.5], vertical_alignment="center")
except TypeError:  # older Streamlit without vertical_alignment
    title_col, nav_col = st.columns([4, 1.5])

with title_col:
    st.title("🤖 KubeAI Enterprise")


with nav_col:
    if st.button("🧠 Chat", key="nav_chat", use_container_width=True):
        st.session_state.active_view = "chat"

    if st.button("📤 Ingestion", key="nav_ingestion", use_container_width=True):
        st.session_state.active_view = "ingestion"

st.caption("Enterprise AI-powered knowledge assistant")
st.divider()

st.sidebar.title("KubeAI")
st.sidebar.caption("Enterprise RAG Platform")
st.sidebar.write("Backend API")
st.sidebar.code(API_BASE_URL)

if st.sidebar.button("Check backend connection", use_container_width=True):
    st.rerun()


# --------------------------------------------------
# Main workspace: Chat or Ingestion
# --------------------------------------------------

if st.session_state.active_view == "chat":

    with st.container():

        st.markdown(
            '<div class="kubeai-section-title">🧠 Chat</div>',
            unsafe_allow_html=True,
        )
        st.caption("Ask questions and explore your knowledge base.")

        # Initialize conversation state.
        if "current_conversation_id" not in st.session_state:
            st.session_state.current_conversation_id = None

        if "chat_messages" not in st.session_state:
            st.session_state.chat_messages = []

        # Conversation controls.
        conversations_status, conversations_data = get_backend_data(
            "/api/chat/"
        )

        col_new, col_refresh = st.columns([3, 1])

        with col_new:
            if st.button("＋ New conversation", type="primary"):
                st.session_state.current_conversation_id = None
                st.session_state.chat_messages = []
                st.rerun()

        with col_refresh:
            if st.button("Refresh history"):
                st.rerun()

        # Select an existing conversation.
        if conversations_status == 200:

            conversation_items = conversations_data.get(
                "conversations", []
            ) if isinstance(conversations_data, dict) else []

            if conversation_items:
                conversation_options = {
                    f"{item.get('title', 'Untitled')} "
                    f"({str(item.get('conversation_id', ''))[:8]})":
                        item.get("conversation_id")
                    for item in conversation_items
                }

                labels = list(conversation_options.keys())

                selected_label = st.selectbox(
                    "Previous conversations",
                    options=labels,
                    index=next(
                        (
                            i for i, label in enumerate(labels)
                            if conversation_options[label]
                            == st.session_state.current_conversation_id
                        ),
                        None,
                    ),
                    placeholder="Select a conversation",
                    key="selected_conversation",
                )

                if selected_label is not None:
                    selected_id = conversation_options[selected_label]

                    if selected_id != st.session_state.current_conversation_id:
                        history_status, history_data = get_backend_data(
                            f"/api/chat/{selected_id}"
                        )

                        if history_status == 200:
                            st.session_state.current_conversation_id = selected_id
                            st.session_state.chat_messages = history_data.get(
                                "messages", []
                            )
                            st.session_state.last_chat_sources = []
                            st.rerun()
                        else:
                            display_api_error(history_status, history_data)

        elif conversations_status != 200:
            display_api_error(conversations_status, conversations_data)

        # Display conversation messages.
        for message in st.session_state.chat_messages:

            role = message.get("role", "assistant")

            with st.chat_message(role):
                st.markdown(message.get("content", ""))

        # Submit a question.
        question = st.chat_input(
            "Ask a question about your uploaded documents..."
        )

        if question:

            with st.chat_message("user"):
                st.markdown(question)

            with st.spinner(
                "Searching your documents and generating an answer..."
            ):
                status_code, result = send_chat_message(
                    question=question,
                    conversation_id=st.session_state.current_conversation_id,
                    top_k=5,
                )

            if status_code == 200:

                st.session_state.current_conversation_id = result.get(
                    "conversation_id"
                )

                # Reload authoritative history from PostgreSQL.
                history_status, history_data = get_backend_data(
                    f"/api/chat/{st.session_state.current_conversation_id}"
                )

                if history_status == 200:
                    st.session_state.chat_messages = history_data.get(
                        "messages", []
                    )

                # Keep the sources returned for this answer.
                st.session_state.last_chat_sources = result.get("sources", [])

                st.rerun()

            else:
                display_api_error(status_code, result)

        # Show sources from the most recent answer.
        sources = st.session_state.get("last_chat_sources", [])

        if sources:
            with st.expander("Sources used for the latest answer"):
                for source in sources:
                    st.markdown(
                        f"**{source.get('filename', 'Unknown document')}**"
                    )
                    st.caption(
                        f"Chunk: {source.get('chunk_index', 'N/A')} | "
                        f"Relevance score: "
                        f"{source.get('score', 0):.4f}"
                    )

        # Delete the selected conversation.
        if st.session_state.current_conversation_id:
            st.divider()

            confirm_delete = st.checkbox(
                "Confirm deletion of this conversation"
            )

            if st.button(
                "Delete current conversation",
                disabled=not confirm_delete,
            ):
                status_code, result = delete_conversation(
                    st.session_state.current_conversation_id
                )

                if status_code == 200:
                    st.session_state.current_conversation_id = None
                    st.session_state.chat_messages = []
                    st.session_state.last_chat_sources = []
                    st.success("Conversation deleted successfully.")
                    st.rerun()
                else:
                    display_api_error(status_code, result)


else:

    with st.container():

        st.markdown(
            '<div class="kubeai-section-title">📤 Ingestion</div>',
            unsafe_allow_html=True,
        )
        st.caption("Upload documents or ingest websites into your knowledge base.")


        st.subheader("📄 Upload a document")

        uploaded_file = st.file_uploader(
            "Choose a PDF, DOCX or TXT or MD document",
            type=ALLOWED_EXTENSIONS,
            help="Maximum file size: 20 MB.",
        )

        if uploaded_file is not None:

            file_size = len(uploaded_file.getvalue())

            st.write(f"**Filename:** {uploaded_file.name}")
            st.write(f"**File size:** {file_size / 1024:.2f} KB")

            if file_size > MAX_FILE_SIZE:
                st.error("File exceeds the maximum allowed size of 20 MB.")

            elif file_size == 0:
                st.error("The selected file is empty.")

            else:
                if st.button("Upload and process document", type="primary"):
                    with st.spinner(
                        "Uploading document, extracting text and generating embeddings..."
                    ):
                        status_code, result = upload_document(uploaded_file)

                    if status_code == 200:
                        st.success("Document uploaded and processed successfully!")

                        st.write("**Document ID**")
                        st.code(result.get("document_id", "Unknown"))

                        st.write("**Processing result**")
                        st.json(result)

                        st.rerun()

                    else:
                        display_api_error(status_code, result)


        st.divider()

        # Website ingestion
        st.subheader("🌐 Ingest a website")

        st.write(
            "Enter a public webpage URL. KubeAI will extract its content, "
            "generate embeddings and add it to the knowledge base."
        )

        website_url = st.text_input(
            "Website URL",
            placeholder="https://www.example.com",
            key="website_url",
        )

        if st.button("Ingest Website", type="primary"):
            if not website_url.strip():
                st.warning("Please enter a website URL.")

            else:
                with st.spinner(
                    "Fetching webpage, extracting content and generating embeddings..."
                ):
                    status_code, result = ingest_website(website_url.strip())

                if status_code == 200:
                    st.success("Website ingested successfully!")

                    st.write("**Page title:**", result.get("title"))
                    st.write("**Source URL:**", result.get("source_url"))
                    st.write("**Chunks created:**", result.get("chunks"))

                    st.code(result.get("document_id", "Unknown"))

                    st.rerun()

                else:
                    display_api_error(status_code, result)

        st.divider()

        # Document inventory

        st.subheader("Document inventory")

        if st.button("Refresh document list"):
            st.rerun()

        list_status, list_data = get_backend_data("/api/documents/")

        if list_status == 200:

            documents = list_data.get("documents", [])

            if not documents:
                st.info("No documents have been uploaded yet.")

            else:
                st.metric("Total documents", len(documents))

                # Summary table
                table_data = []

                for document in documents:
                    table_data.append({
                        "Filename": document.get("filename"),
                        "Status": document.get("status"),
                        "Chunks": document.get("chunk_count"),
                        "File size (KB)": round(
                            document.get("file_size", 0) / 1024, 2
                        ),
                        "Uploaded": str(document.get("created_at", "")),
                    })

                st.dataframe(
                    table_data,
                    use_container_width=True,
                    hide_index=True,
                )

                # Individual document details and deletion
                st.subheader("Document management")

                for document in documents:

                    document_id = str(document.get("id"))
                    filename = document.get("filename", "Unknown filename")

                    with st.expander(f"📄 {filename}"):

                        col1, col2 = st.columns(2)

                        source_url = document.get("source_url")
                        if source_url:
                            st.write("**Website source**")
                            st.markdown(f"[{source_url}]({source_url})")

                        with col1:
                            st.write("**Document ID**")
                            st.code(document_id)

                            st.write("**Content type**")
                            st.write(document.get("content_type"))

                            st.write("**Processing status**")
                            st.write(document.get("status"))

                        with col2:
                            st.write("**Chunk count**")
                            st.write(document.get("chunk_count"))

                            st.write("**File size**")
                            st.write(
                                f"{document.get('file_size', 0) / 1024:.2f} KB"
                            )

                            st.write("**Created at**")
                            st.write(str(document.get("created_at")))

                        if document.get("error_message"):
                            st.error(document["error_message"])

                        st.divider()

                        confirm_delete = st.checkbox(
                            f"I confirm deletion of {filename}",
                            key=f"confirm_delete_{document_id}",
                        )

                        if st.button(
                            "Delete document",
                            key=f"delete_{document_id}",
                            disabled=not confirm_delete,
                        ):
                            with st.spinner("Deleting document and its vectors..."):
                                delete_status, delete_result = delete_document(
                                    document_id
                                )

                            if delete_status == 200:
                                st.success("Document deleted successfully.")
                                st.rerun()
                            else:
                                display_api_error(delete_status, delete_result)

        else:
            display_api_error(list_status, list_data)


# --------------------------------------------------
# Platform status (overview, application information, dependency health)
# --------------------------------------------------

st.divider()


# --------------------------------------------------
# Backend health and application information
# --------------------------------------------------

health_status, health_data = get_backend_data("/health/ready")
info_status, info_data = get_backend_data("/api/system/info")


# --------------------------------------------------
# Platform overview
# --------------------------------------------------


st.subheader("Platform Overview")
st.caption(
    "Enterprise AI-powered knowledge assistant "
    "built on Retrieval-Augmented Generation (RAG)."
)

# Live platform health metrics
postgres_health = (
    health_data.get("dependencies", {}).get("postgres", {})
    if isinstance(health_data, dict) else {}
)
qdrant_health = (
    health_data.get("dependencies", {}).get("qdrant", {})
    if isinstance(health_data, dict) else {}
)

health_col1, health_col2, health_col3 = st.columns(3)

with health_col1:
    st.metric(
        "Backend API",
        "Healthy" if health_status == 200 else "Unavailable",
    )

with health_col2:
    st.metric(
        "PostgreSQL",
        "Connected" if postgres_health.get("status") == "connected"
        else "Unavailable",
    )

with health_col3:
    st.metric(
        "Qdrant",
        "Connected" if qdrant_health.get("status") == "connected"
        else "Unavailable",
    )

# Platform capabilities
st.markdown("#### Core Capabilities")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 📄")
    st.markdown("**Document Intelligence**")
    st.caption(
        "Upload, process and index documents "
        "for intelligent knowledge retrieval."
    )

with col2:
    st.markdown("### 🌐")
    st.markdown("**Website Knowledge Ingestion**")
    st.caption(
        "Extract website content and make it "
        "searchable through semantic retrieval."
    )

with col3:
    st.markdown("### 🤖")
    st.markdown("**AI-Powered Conversations**")
    st.caption(
        "Ask natural-language questions and "
        "receive context-aware answers."
    )

st.divider()

# Architecture
st.markdown("#### Platform Architecture")

st.markdown("""
| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Streamlit | User interface |
| Backend | FastAPI / Python | API and RAG orchestration |
| LLM | Qwen 2.5 | Answer generation |
| Embeddings | Sentence Transformers | Text vectorization |
| Vector Database | Qdrant | Semantic search |
| Database | PostgreSQL | Application data |
| Container Platform | Docker / Kubernetes | Deployment and orchestration |
| GitOps | Argo CD | Continuous deployment |
| CI/CD | GitHub Actions | Build, test and security scanning |
| Gateway | Traefik | Application traffic routing |
""")

st.divider()

# RAG workflow
st.markdown("#### How KubeAI Works")

st.info(
    "Knowledge Sources → Document Processing → Text Chunking → "
    "Vector Embeddings → Qdrant Retrieval → Qwen LLM → AI Response"
)

st.caption(
    "Powered by Python, FastAPI, Kubernetes, Qdrant, PostgreSQL "
    "and an OpenAI-compatible local LLM endpoint."
)



# --------------------------------------------------
# Application information
# --------------------------------------------------

st.divider()
st.subheader("Application Information")

if info_status == 200:
    info_col1, info_col2 = st.columns(2)

    with info_col1:
        st.write("**Application**")
        st.write(info_data.get("application", "Unknown"))

        st.write("**Version**")
        st.write(info_data.get("version", "Unknown"))

    with info_col2:
        st.write("**LLM Model**")
        st.code(info_data.get("llm_model", "Not configured"))

        st.write("**Vector Database URL**")
        st.code(info_data.get("qdrant_url", "Not configured"))
else:
    st.error("Unable to retrieve application information from FastAPI.")
    st.json(info_data)


# --------------------------------------------------
# Dependency health
# --------------------------------------------------

st.divider()
st.subheader("Dependency Health")

if health_status == 200:

    dependencies = health_data.get("dependencies", {})

    postgres_status = dependencies.get("postgres", {}).get("status")
    qdrant_status = dependencies.get("qdrant", {}).get("status")

    if postgres_status == "connected" and qdrant_status == "connected":
        st.success("All backend dependencies are healthy.")
    else:
        st.warning("The backend is responding, but one or more dependencies are not connected.")

    # PostgreSQL details
    postgres = dependencies.get("postgres", {})

    with st.container(border=True):
        st.markdown("### 🐘 PostgreSQL")

        pg_col1, pg_col2 = st.columns(2)

        with pg_col1:
            st.write("**Connection Status**")
            if postgres.get("status") == "connected":
                st.success("Connected")
            else:
                st.error("Disconnected")

            st.write("**Database**")
            st.write(postgres.get("database", "Unknown"))

        with pg_col2:
            st.write("**Server Version**")
            version = postgres.get("version", "Unknown")
            st.write(version)

    # Qdrant details
    qdrant = dependencies.get("qdrant", {})

    with st.container(border=True):
        st.markdown("### 🗄️ Qdrant")

        qd_col1, qd_col2 = st.columns(2)

        with qd_col1:
            st.write("**Connection Status**")
            if qdrant.get("status") == "connected":
                st.success("Connected")
            else:
                st.error("Disconnected")

            st.write("**Database**")
            st.write(qdrant.get("database", "Unknown"))

        with qd_col2:
            st.write("**Collections**")

            collections = qdrant.get("collections", [])

            if collections:
                for collection in collections:
                    st.write(f"📁 `{collection}`")
            else:
                st.info("No collections found.")

else:
    st.error(
        f"Backend readiness check failed (HTTP {health_status})."
    )

    error_details = health_data.get("detail", health_data)
    st.json(error_details)


# --------------------------------------------------
# Footer
# --------------------------------------------------


st.html(
    f"""
    <style>
        .footer {{
            text-align: center;
            padding: 20px 15px;
            margin-top: 30px;
            border-top: 1px solid rgba(128, 128, 128, 0.3);
            font-size: 14px;
            color: #aab8ce;
        }}

        .footer p {{
            margin: 12px 0;
        }}

        .footer a {{
            color: #8bbcff;
            text-decoration: none;
            font-weight: 600;
        }}

        .footer a:hover {{
            text-decoration: underline;
        }}
    </style>

    <div class="footer">
        <div>
            🚀 KubeAI Enterprise | Platform Engineering Lab
        </div>

        <p>
            DevOps • DevSecOps • Docker • Kubernetes • Terraform •
            Python • AI & MLOps • AWS • Azure
        </p>

        <p>
            🔗 <a href="https://www.linkedin.com/in/shaikh-huda-shams-617aa530/"
            target="_blank">LinkedIn Profile</a>
        </p>

        <p>
            💻 <a href="https://github.com/shaikh4git/"
            target="_blank">GitHub Repositories</a>
        </p>

        <p>Designed and Developed by Shaikh S Huda</p>
    </div>
    """
)
st.divider()