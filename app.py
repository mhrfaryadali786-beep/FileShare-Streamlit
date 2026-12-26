
import streamlit as st
import sqlite3
import secrets
import hmac
import mimetypes
from pathlib import Path
from datetime import datetime, date, time

# ---------------- CONFIGURATION ----------------

st.set_page_config(
    page_title="Secure FileShare",
    page_icon="🔐",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
DB_PATH = BASE_DIR / "data" / "fileshare.db"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

MAX_SIZE = 20 * 1024 * 1024

# ---------------- DATABASE ----------------

def connect_db():
    return sqlite3.connect(DB_PATH)

def initialize_database():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                kind TEXT NOT NULL,
                original_name TEXT,
                stored_name TEXT,
                content TEXT,
                created_at TEXT NOT NULL,
                expires_at TEXT
            )
        """)

def generate_code():
    return secrets.token_hex(5).upper()

def get_share(code):
    with connect_db() as conn:
        return conn.execute(
            "SELECT * FROM shares WHERE code=?",
            (code.strip().upper(),)
        ).fetchone()

def is_expired(expiry):
    if not expiry:
        return False
    return datetime.fromisoformat(expiry) <= datetime.now()

def create_share(kind, original_name=None,
                 stored_name=None, content=None,
                 expiry=None):
    code = generate_code()

    with connect_db() as conn:
        conn.execute("""
            INSERT INTO shares
            (code, kind, original_name, stored_name,
             content, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            code, kind, original_name, stored_name,
            content,
            datetime.now().isoformat(timespec="seconds"),
            expiry
        ))

    return code

initialize_database()

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: #f3f7fc;
}
.block-container {
    max-width: 1150px;
    padding-top: 2rem;
}
.hero {
    background: linear-gradient(110deg,#0875e8,#08b9df);
    color: white;
    text-align: center;
    padding: 30px 15px;
    border-radius: 16px;
    margin-bottom: 20px;
}
.hero h1 {
    color: white;
    font-size: 34px;
}
.hero p {
    color: white;
    font-size: 16px;
}
.card {
    background: white;
    border: 1px solid #e1e7ef;
    border-radius: 13px;
    padding: 22px;
    margin-bottom: 15px;
}
div.stButton > button {
    border-radius: 8px;
}
footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>🔐 Secure FileShare</h1>
    <p>Upload, store and securely share your files</p>
</div>
""", unsafe_allow_html=True)

# ---------------- EXPIRY FUNCTION ----------------

def expiry_selector(key):
    enabled = st.checkbox(
        "Set expiry date and time",
        key=key
    )

    if not enabled:
        return None

    selected_date = st.date_input(
        "Expiry Date",
        value=date.today(),
        key=key + "_date"
    )

    selected_time = st.time_input(
        "Expiry Time",
        value=time(23, 59),
        key=key + "_time"
    )

    selected = datetime.combine(selected_date, selected_time)

    if selected <= datetime.now():
        st.warning("Please select a future date and time.")
        return "INVALID"

    return selected.isoformat(timespec="seconds")

# ---------------- NAVIGATION ----------------

st.sidebar.title("🔐 FileShare")

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Upload File",
        "Share Text",
        "Download",
        "Admin Panel"
    ]
)

st.sidebar.divider()
st.sidebar.info("Maximum upload size: 20 MB")
st.sidebar.caption("Secure FileShare © 2026")

# ---------------- HOME ----------------

if page == "Home":

    st.subheader("Welcome to Secure FileShare")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="card">
        <h2>📤</h2>
        <h3>Upload Files</h3>
        <p>Upload your files and get a unique code.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="card">
        <h2>📝</h2>
        <h3>Share Text</h3>
        <p>Share text using a unique code.</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="card">
        <h2>📥</h2>
        <h3>Download</h3>
        <p>Get shared files using a code.</p>
        </div>
        """, unsafe_allow_html=True)

    st.info("Choose a feature from the sidebar to get started.")

# ---------------- UPLOAD FILE ----------------

elif page == "Upload File":

    st.subheader("📤 Upload Your File")

    uploaded_file = st.file_uploader(
        "Select a file from your computer"
    )

    expiry = expiry_selector("file_expiry")

    if st.button("Upload File", type="primary"):

        if uploaded_file is None:
            st.error("Please select a file.")

        elif uploaded_file.size > MAX_SIZE:
            st.error("Maximum file size is 20 MB.")

        elif expiry == "INVALID":
            st.error("Select a valid future expiry.")

        else:
            code = generate_code()
            extension = Path(uploaded_file.name).suffix
            stored_name = secrets.token_hex(16) + extension

            file_path = UPLOAD_DIR / stored_name
            file_path.write_bytes(uploaded_file.getvalue())

            try:
                with connect_db() as conn:
                    conn.execute("""
                        INSERT INTO shares
                        (code, kind, original_name, stored_name,
                         created_at, expires_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        code,
                        "file",
                        Path(uploaded_file.name).name,
                        stored_name,
                        datetime.now().isoformat(timespec="seconds"),
                        expiry
                    ))

                st.success("File uploaded successfully!")
                st.write("Your Share Code:")
                st.code(code)

                if expiry:
                    st.caption("Expires: " + expiry)
                else:
                    st.caption("This file has no expiry date.")

            except Exception as error:
                file_path.unlink(missing_ok=True)
                st.error("Upload failed: " + str(error))

# ---------------- SHARE TEXT ----------------

elif page == "Share Text":

    st.subheader("📝 Share Your Text")

    text_content = st.text_area(
        "Enter your text",
        height=180,
        max_chars=10000
    )

    expiry = expiry_selector("text_expiry")

    if st.button("Share Text", type="primary"):

        if not text_content.strip():
            st.error("Please enter some text.")

        elif expiry == "INVALID":
            st.error("Select a valid future expiry.")

        else:
            try:
                code = create_share(
                    kind="text",
                    content=text_content.strip(),
                    expiry=expiry
                )
                st.success("Text shared successfully!")
                st.write("Your Share Code:")
                st.code(code)
            except Exception as error:
                st.error("Could not share text: " + str(error))

# ---------------- DOWNLOAD ----------------

elif page == "Download":

    st.subheader("📥 Download Shared Content")

    code = st.text_input(
        "Enter Share Code",
        placeholder="Enter your share code"
    )

    if st.button("Find Shared Content", type="primary"):

        if not code.strip():
            st.warning("Enter a share code.")

        else:
            item = get_share(code)

            if not item:
                st.error("Share code not found.")

            elif is_expired(item[7]):
                st.error("This share has expired.")

            elif item[2] == "text":

                st.success("Shared text found!")

                st.text_area(
                    "Shared Text",
                    value=item[5] or "",
                    height=200
                )

                st.download_button(
                    "Download Text",
                    data=item[5] or "",
                    file_name="shared-text.txt",
                    mime="text/plain"
                )

            else:
                file_path = UPLOAD_DIR / item[4]

                if not file_path.is_file():
                    st.error("File is no longer available.")

                else:
                    st.success("File is ready!")

                    mime_type = (
                        mimetypes.guess_type(item[3])[0]
                        or "application/octet-stream"
                    )

                    st.download_button(
                        "⬇ Download File",
                        data=file_path.read_bytes(),
                        file_name=item[3],
                        mime=mime_type
                    )

# ---------------- ADMIN PANEL ----------------

elif page == "Admin Panel":

    st.subheader("🔐 Admin Dashboard")

    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:

        st.info("Admin login required.")

        password = st.text_input(
            "Admin Password",
            type="password"
        )

        if st.button("Admin Login", type="primary"):

            admin_password = st.secrets.get(
                "ADMIN_PASSWORD", ""
            )

            if admin_password and hmac.compare_digest(
                password, admin_password
            ):
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("Incorrect password.")

    else:

        col1, col2 = st.columns([4, 1])

        with col1:
            st.success("Admin access granted.")

        with col2:
            if st.button("Logout"):
                st.session_state.admin_logged_in = False
                st.rerun()

        with connect_db() as conn:
            records = conn.execute(
                "SELECT * FROM shares ORDER BY id DESC"
            ).fetchall()

        total = len(records)
        files = sum(1 for x in records if x[2] == "file")
        texts = sum(1 for x in records if x[2] == "text")
        expired = sum(1 for x in records if is_expired(x[7]))

        a, b, c, d = st.columns(4)

        a.metric("Total Shares", total)
        b.metric("Files", files)
        c.metric("Shared Text", texts)
        d.metric("Expired", expired)

        st.divider()
        st.subheader("📁 Manage All Shares")

        if not records:
            st.info("No shares available.")

        for item in records:

            with st.container(border=True):

                if item[2] == "file":
                    st.write("📄 File:", item[3])
                else:
                    st.write("📝 Shared Text")

                st.write("Share Code:", item[1])
                st.caption("Created: " + item[6])

                if is_expired(item[7]):
                    st.error("Expired")
                elif item[7]:
                    st.caption("Expires: " + item[7])
                else:
                    st.caption("Expiry: Never")

                if st.button(
                    "🗑️ Delete Share",
                    key=f"admin_delete_{item[0]}"
                ):

                    if item[2] == "file" and item[4]:
                        file_path = UPLOAD_DIR / item[4]

                        if file_path.is_file():
                            file_path.unlink()

                    with connect_db() as conn:
                        conn.execute(
                            "DELETE FROM shares WHERE id=?",
                            (item[0],)
                        )

                    st.success("Share deleted successfully.")
                    st.rerun()

# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    "<p style='text-align:center;color:#777'>"
    "Secure FileShare © 2026"
    "</p>",
    unsafe_allow_html=True
)
