import streamlit as st
from dotenv import load_dotenv
import requests
from requests.auth import HTTPBasicAuth
import os

# -----------------------------
# Branding & App Setup (HealthHive)
# -----------------------------
load_dotenv()
API_URL = os.getenv("API_URL")

st.set_page_config(
    page_title="HealthHive • RBAC RAG Chatbot",
    page_icon="🐝",
    layout="wide",
)

# Minimal custom styling to elevate the UI without changing functionality
st.markdown(
    """
    <style>
    :root {
        --hh-brand: #6c47ff; /* HealthHive primary */
        --hh-accent: #ffd166; /* Honey accent */
    }
    .hh-header h1 { margin-bottom: 0.2rem !important; }
    .hh-sub { color: #6b7280; }
    .hh-badge {
        display: inline-block; padding: 0.2rem 0.6rem; border-radius: 999px;
        background: rgba(108,71,255,0.1); color: var(--hh-brand); font-weight: 600;
        border: 1px solid rgba(108,71,255,0.2);
    }
    .hh-card { border: 1px solid #e5e7eb; border-radius: 16px; padding: 1rem 1.2rem; background: #ffffffaa; }
    .hh-answer { border-left: 4px solid var(--hh-brand); padding-left: 0.9rem; }
    .hh-footer { text-align:center; color:#6b7280; font-size:0.9rem; margin-top:2rem; }
    .stButton>button { border-radius: 999px; font-weight: 600; }
    .hh-upload .stFileUploader { border-radius: 14px; }
    .hh-divider { border-top: 1px dashed #e5e7eb; margin: 1rem 0 0.5rem 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------
# Session state initialization (unchanged functionality)
# -----------------------------
if "username" not in st.session_state:
    st.session_state.username = ""
    st.session_state.password = ""
    st.session_state.role = ""
    st.session_state.logged_in = False
    st.session_state.mode = "auth"

# -----------------------------
# Helpers
# -----------------------------


def get_auth():
    """Return Basic Auth using session creds (unchanged)."""
    return HTTPBasicAuth(st.session_state.username, st.session_state.password)


# -----------------------------
# Sidebar (branding + session info)
# -----------------------------
with st.sidebar:
    st.markdown("## 🐝 HealthHive")
    st.caption("Healthcare RBAC RAG Assistant")

    if st.session_state.get("logged_in"):
        st.markdown("---")
        st.markdown(f"**User:** `{st.session_state.username}`")
        st.markdown(
            f"**Role:** <span class='hh-badge'>{st.session_state.role}</span>",
            unsafe_allow_html=True,
        )
        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.password = ""
            st.session_state.role = ""
            st.session_state.mode = "auth"
            st.rerun()
    else:
        st.info("Welcome to **HealthHive**. Please login or sign up to continue.")

    st.markdown("---")
    st.caption(
        "🔐 Role-Based Access: Admins can upload role-specific PDFs. Others can chat."
    )

# -----------------------------
# Auth UI (login / signup)
# -----------------------------


def auth_ui():
    st.markdown("<div class='hh-header'>", unsafe_allow_html=True)
    st.title("HealthHive — Healthcare RBAC RAG")
    st.markdown(
        "<p class='hh-sub'>Secure, role-aware medical search powered by RAG.</p>",
        unsafe_allow_html=True,
    )
    st.markdown("</div>")

    tab1, tab2 = st.tabs(["🔑 Login", "🆕 Signup"])

    # Login
    with tab1:
        with st.container():
            c1, c2 = st.columns([1, 1])
            with c1:
                username = st.text_input(
                    "Username", key="login_user", placeholder="e.g. dr_smith"
                )
            with c2:
                password = st.text_input(
                    "Password",
                    type="password",
                    key="login_pass",
                    placeholder="••••••••",
                )

            login_col1, login_col2 = st.columns([1, 3])
            with login_col1:
                if st.button("Login", type="primary"):
                    with st.spinner("Authenticating..."):
                        res = requests.get(
                            f"{API_URL}/login", auth=HTTPBasicAuth(username, password)
                        )
                    if res.status_code == 200:
                        user_data = res.json()
                        st.session_state.username = username
                        st.session_state.password = password
                        st.session_state.role = user_data["role"]
                        st.session_state.logged_in = True
                        st.session_state.mode = "chat"
                        st.success(f"Welcome {username}")
                        st.rerun()
                    else:
                        try:
                            st.error(res.json().get("detail", "Login failed"))
                        except Exception:
                            st.error("Login failed")

    # Signup
    with tab2:
        with st.container():
            c1, c2, c3 = st.columns([1, 1, 1])
            with c1:
                new_user = st.text_input(
                    "New Username", key="signup_user", placeholder="choose a username"
                )
            with c2:
                new_pass = st.text_input(
                    "New Password",
                    type="password",
                    key="signup_pass",
                    placeholder="create a strong password",
                )
            with c3:
                new_role = st.selectbox(
                    "Choose Role",
                    ["admin", "doctor", "nurse", "patient", "other"],
                    index=1,
                )

            if st.button("Create Account", type="secondary"):
                payload = {"username": new_user, "password": new_pass, "role": new_role}
                with st.spinner("Creating your account..."):
                    res = requests.post(f"{API_URL}/signup", json=payload)
                if res.status_code == 200:
                    st.success("Signup successful! You can login.")
                else:
                    try:
                        st.error(res.json().get("detail", "Signup failed"))
                    except Exception:
                        st.error("Signup failed")


# -----------------------------
# Upload PDF (Admin only)
# -----------------------------


def upload_docs():
    st.markdown("### 📄 Upload Reference PDFs (Admin)")
    st.caption(
        "Attach clinical PDFs and target a role. HealthHive will restrict access accordingly."
    )

    with st.container():
        st.markdown("<div class='hh-card hh-upload'>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Choose a PDF file", type=["pdf"], help="Only PDF files are accepted."
        )
        role_for_doc = st.selectbox(
            "Target Role for docs", ["doctor", "nurse", "patient", "other"], index=0
        )
        if st.button("Upload Document 🠝", use_container_width=False):
            if uploaded_file:
                files = {
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        "application/pdf",
                    )
                }
                data = {"role": role_for_doc}
                with st.spinner("Uploading and indexing..."):
                    res = requests.post(
                        f"{API_URL}/upload_docs",
                        files=files,
                        data=data,
                        auth=get_auth(),
                    )
                if res.status_code == 200:
                    doc_info = res.json()
                    st.success(f"Uploaded: {uploaded_file.name}")
                    st.info(
                        f"Doc Id: {doc_info['doc_id']} • Access: {doc_info['accessible_to']}"
                    )
                else:
                    try:
                        st.error(res.json().get("detail", "Upload failed"))
                    except Exception:
                        st.error("Upload failed")
            else:
                st.warning("Please upload a file")
        st.markdown("</div>", unsafe_allow_html=True)


# -----------------------------
# Chat Interface (all roles)
# -----------------------------


def chat_interface():
    st.markdown("### 💬 Ask a healthcare question")
    st.caption(
        "HealthHive uses your role to retrieve the most relevant, authorized context."
    )

    msg = st.text_area(
        "Your query",
        height=120,
        placeholder="e.g., What are first-line treatments for hypertension in adults?",
    )

    if st.button("Send", type="primary"):
        if not msg.strip():
            st.warning("Please enter a query")
        else:
            with st.spinner("Thinking with RAG..."):
                res = requests.post(
                    f"{API_URL}/chat", data={"message": msg}, auth=get_auth()
                )
            if res.status_code == 200:
                reply = res.json()
                st.markdown("#### Answer")
                st.markdown("<div class='hh-card hh-answer'>", unsafe_allow_html=True)
                st.markdown(reply.get("answer", ""))
                st.markdown("</div>", unsafe_allow_html=True)

                if reply.get("sources"):
                    st.markdown(
                        "<div class='hh-divider'></div>", unsafe_allow_html=True
                    )
                    with st.expander("Sources"):
                        for src in reply["sources"]:
                            # Render as link if it looks like a URL; otherwise plain text
                            if isinstance(src, str) and (
                                src.startswith("http://") or src.startswith("https://")
                            ):
                                st.markdown(f"- [{src}]({src})")
                            else:
                                st.markdown(f"- {src}")
            else:
                try:
                    st.error(res.json().get("detail", "Something is wrong."))
                except Exception:
                    st.error("Something is wrong.")


# -----------------------------
# Main Flow (unchanged logic)
# -----------------------------
if not st.session_state.logged_in:
    auth_ui()
else:
    st.markdown("<div class='hh-header'>", unsafe_allow_html=True)
    st.title(f"Welcome, {st.session_state.username}")
    st.markdown(
        f"<p class='hh-sub'>You are signed in to <b>HealthHive</b>. Role: <span class='hh-badge'>{st.session_state.role}</span></p>",
        unsafe_allow_html=True,
    )
    st.markdown("</div>")

    if st.session_state.role == "admin":
        upload_docs()
        st.divider()
        chat_interface()
    else:
        chat_interface()

    st.markdown(
        "<div class='hh-footer'>🐝 HealthHive — Secure, role-aware medical assistance.</div>",
        unsafe_allow_html=True,
    )
