
import streamlit as st
import sqlite3
import secrets
import hmac
import mimetypes
from pathlib import Path
from datetime import datetime, date, time

# ==================================================
# CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FileShare | Secure File Sharing",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
DB_PATH = BASE_DIR / "data" / "fileshare.db"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

MAX_SIZE = 20 * 1024 * 1024

# ==================================================
# DATABASE
# ==================================================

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

# ==================================================
# PREMIUM UI DESIGN
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #f5f7ff;
    color: #172033;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101a35, #172b50);
}

section[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

section[data-testid="stSidebar"] .stRadio label {
    padding: 9px 10px;
    border-radius: 9px;
}

/* Hero */
.hero {
    background: linear-gradient(120deg, #172554 0%, #3155c8 55%, #7c3aed 100%);
    padding: 48px 25px;
    border-radius: 24px;
    color: white;
    text-align: center;
    margin-bottom: 28px;
    box-shadow: 0 14px 35px rgba(49, 85, 200, .22);
}

.hero h1 {
    color: white !important;
    font-size: 39px !important;
    font-weight: 800 !important;
    margin-bottom: 12px;
}

.hero p {
    color: #e5eaff !important;
    font-size: 16px;
    margin-bottom: 0;
}

.hero-tag {
    display: inline-block;
    background: rgba(255,255,255,.15);
    border: 1px solid rgba(255,255,255,.25);
    padding: 7px 15px;
    border-radius: 30px;
    font-size: 12px;
    margin-bottom: 16px;
}

/* Cards */
.feature-card {
    background: white;
    border: 1px solid #e7eaf3;
    border-radius: 18px;
    padding: 25px 22px;
    min-height: 190px;
    box-shadow: 0 5px 18px rgba(20,35,70,.045);
    transition: .2s ease;
}

.feature-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 25px rgba(20,35,70,.09);
}

.feature-icon {
    font-size: 32px;
    margin-bottom: 12px;
}

.feature-card h3 {
    color: #18264a;
    font-size: 19px;
    font-weight: 700;
}

.feature-card p {
    color: #718096;
    font-size: 13px;
    line-height: 1.7;
}

/* Section heading */
.section-heading {
    color: #172554;
    font-size: 25px;
    font-weight: 800;
    margin: 15px 0 7px 0;
}

.section-subtitle {
    color: #718096;
    font-size: 14px;
    margin-bottom: 22px;
}

/* Buttons */
div.stButton > button,
div.stDownloadButton > button {
    border: none;
    border-radius: 11px;
    min-height: 43px;
    font-weight: 700;
    transition: .2s ease;
}

div.stButton > button[kind="primary"] {
    background: linear-gradient(100deg, #3155c8, #7442dc);
    color: white;
}

div.stButton > button:hover,
div.stDownloadButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 7px 16px rgba(49,85,200,.18);
}

/* Inputs */
.stTextInput input,
.stTextArea textarea {
    border-radius: 11px !important;
    border: 1px solid #dce2ef !important;
    background: #ffffff !important;
}

[data-testid="stFileUploader"] {
    background: #ffffff;
    border: 2px dashed #aab9e8;
    border-radius: 16px;
    padding: 12px;
}

.stDateInput input,
.stTimeInput input {
    border-radius: 10px !important;
}

/* Metrics */
[data-testid="stMetric"] {
    background: white;
    padding: 17px;
    border: 1px solid #e7eaf3;
    border-radius: 15px;
    box-shadow: 0 4px 15px rgba(20,35,70,.04);
}

[data-testid="stMetricValue"] {
    color: #3155c8;
    font-weight: 800;
}

/* Footer */
.custom-footer {
    text-align: center;
    color: #8792a8;
    padding: 24px 5px 8px 5px;
    font-size: 13px;
}

.custom-footer strong {
    color: #3155c8;
}

#MainMenu, footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


def show_hero(title, subtitle, tag="SECURE FILE SHARING"):
    st.markdown(f"""
    <div class="hero">
        <div class="hero-tag">🔐 {tag}</div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def show_heading(title, subtitle):
    st.markdown(f"""
    <div class="section-heading">{title}</div>
    <div class="section-subtitle">{subtitle}</div>
    """, unsafe_allow_html=True)


# ==================================================
# EXPIRY SELECTOR
# ==================================================

def expiry_selector(key):
    enabled = st.checkbox(
        "⏳ Set expiry date and time",
        key=key
    )

    if not enabled:
        return None

    col1, col2 = st.columns(2)

    with col1:
        selected_date = st.date_input(
            "Expiry Date",
            value=date.today(),
            key=key + "_date"
        )

    with col2:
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


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.markdown("""
    <div style="text-align:center;padding:15px 5px 25px 5px;">
        <div style="font-size:43px;">🔐</div>
        <div style="font-size:23px;font-weight:800;">FileShare</div>
        <div style="font-size:11px;color:#b9c8ed;">
            SHARE SMART. SHARE SECURE.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            "Home",
            "Upload File",
            "Share Text",
            "Download",
            "Admin Panel"
        ],
        label_visibility="visible"
    )

    st.divider()

    st.markdown("""
    <div style="background:rgba(255,255,255,.09);
                padding:15px;border-radius:12px;">
        <div style="font-size:14px;font-weight:700;">
            🛡️ FileShare Protection
        </div>
        <div style="font-size:12px;color:#d0dcf6;margin-top:7px;">
            Maximum upload size: 20 MB
        </div>
        <div style="font-size:12px;color:#d0dcf6;">
            Share using unique codes
        </div>
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# HOME
# ==================================================

if page == "Home":

    show_hero(
        "Share Files. Simply.",
        "Upload, share and download your files using unique sharing codes."
    )

    show_heading(
        "Everything You Need",
        "A simple and convenient way to share your digital content."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📤</div>
            <h3>Upload Files</h3>
            <p>Upload your files and instantly receive a unique sharing code.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📝</div>
            <h3>Share Text</h3>
            <p>Share notes, messages and important text through a simple code.</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📥</div>
            <h3>Download</h3>
            <p>Enter a valid sharing code to access your shared content.</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown("""
    <div class="feature-card" style="min-height:unset;">
        <h3>✨ Easy. Fast. Convenient.</h3>
        <p>
            No account required for regular users.
            Choose a feature from the sidebar and start sharing.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("📤 Upload a File", use_container_width=True):
            st.session_state["navigation_choice"] = "Upload File"
            st.rerun()

    with col2:
        if st.button("📥 Download a File", use_container_width=True):
            st.session_state["navigation_choice"] = "Download"
            st.rerun()


# ==================================================
# UPLOAD FILE
# ==================================================

elif page == "Upload File":

    show_hero(
        "Upload Your File",
        "Choose a file and create your unique sharing code.",
        "FILE UPLOAD"
    )

    show_heading(
        "📤 Select Your File",
        "Maximum file size is 20 MB."
    )

    uploaded_file = st.file_uploader(
        "Choose a file from your computer",
        help="Select the file you want to share."
    )

    if uploaded_file:
        st.success(f"Selected: {uploaded_file.name}")
        st.caption(f"File size: {uploaded_file.size / (1024 * 1024):.2f} MB")

    st.divider()

    expiry = expiry_selector("file_expiry")

    if st.button("🚀 Upload & Generate Code", type="primary",
                 use_container_width=True):

        if uploaded_file is None:
            st.error("Please select a file first.")

        elif uploaded_file.size > MAX_SIZE:
            st.error("Maximum file size is 20 MB.")

        elif expiry == "INVALID":
            st.error("Please select a valid future expiry.")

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

                st.success("Your file has been uploaded successfully!")

                st.markdown("### 🎉 Your Share Code")
                st.code(code)

                st.info("Copy this code and share it with the person who needs your file.")

                if expiry:
                    st.caption("Expires: " + expiry)
                else:
                    st.caption("Expiry: No expiry date set.")

            except Exception as error:
                file_path.unlink(missing_ok=True)
                st.error("Upload failed: " + str(error))


# ==================================================
# SHARE TEXT
# ==================================================

elif page == "Share Text":

    show_hero(
        "Share Your Text",
        "Create a unique code for your notes and messages.",
        "TEXT SHARING"
    )

    show_heading(
        "📝 Enter Your Content",
        "Write or paste your text below. Maximum 10,000 characters."
    )

    text_content = st.text_area(
        "Your Message",
        height=220,
        max_chars=10000,
        placeholder="Type or paste your text here..."
    )

    st.caption(f"{len(text_content)} / 10,000 characters")

    expiry = expiry_selector("text_expiry")

    if st.button("✨ Generate Share Code", type="primary",
                 use_container_width=True):

        if not text_content.strip():
            st.error("Please enter some text.")

        elif expiry == "INVALID":
            st.error("Please select a valid future expiry.")

        else:
            try:
                code = create_share(
                    kind="text",
                    content=text_content.strip(),
                    expiry=expiry
                )

                st.success("Your text has been shared successfully!")

                st.markdown("### 🎉 Your Share Code")
                st.code(code)

                st.info("Copy this code to share your text.")

            except Exception as error:
                st.error("Could not share text: " + str(error))


# ==================================================
# DOWNLOAD
# ==================================================

elif page == "Download":

    show_hero(
        "Download Shared Content",
        "Enter your unique sharing code to access your content.",
        "QUICK DOWNLOAD"
    )

    show_heading(
        "📥 Find Your Shared Content",
        "Enter the code you received from the sender."
    )

    code = st.text_input(
        "Share Code",
        placeholder="Example: A1B2C3D4E5"
    )

    if st.button("🔍 Find My Content", type="primary",
                 use_container_width=True):

        if not code.strip():
            st.warning("Please enter a share code.")

        else:
            item = get_share(code)

            if not item:
                st.error("Share code not found. Please check your code.")

            elif is_expired(item[7]):
                st.error("This share has expired.")

            elif item[2] == "text":

                st.success("Your shared text is ready!")

                st.text_area(
                    "Shared Text",
                    value=item[5] or "",
                    height=220
                )

                st.download_button(
                    "⬇️ Download Text",
                    data=item[5] or "",
                    file_name="shared-text.txt",
                    mime="text/plain",
                    use_container_width=True
                )

            else:
                file_path = UPLOAD_DIR / item[4]

                if not file_path.is_file():
                    st.error("This file is no longer available.")

                else:
                    st.success("Your file is ready to download!")

                    st.markdown(f"""
                    <div class="feature-card" style="min-height:unset;">
                        <div class="feature-icon">📄</div>
                        <h3>{item[3]}</h3>
                        <p>Your requested file is available.</p>
                    </div>
                    """, unsafe_allow_html=True)

                    mime_type = (
                        mimetypes.guess_type(item[3])[0]
                        or "application/octet-stream"
                    )

                    st.download_button(
                        "⬇️ Download File",
                        data=file_path.read_bytes(),
                        file_name=item[3],
                        mime=mime_type,
                        use_container_width=True
                    )


# ==================================================
# ADMIN PANEL
# ==================================================

elif page == "Admin Panel":

    show_hero(
        "Admin Dashboard",
        "Manage shared files, text and platform activity.",
        "ADMIN CONTROL CENTER"
    )

    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:

        st.markdown("""
        <div class="feature-card" style="max-width:600px;margin:auto;">
            <div class="feature-icon">🔐</div>
            <h3>Administrator Login</h3>
            <p>Enter your administrator password to access the dashboard.</p>
        </div>
        """, unsafe_allow_html=True)

        password = st.text_input(
            "Admin Password",
            type="password",
            placeholder="Enter admin password"
        )

        if st.button("🔓 Login to Dashboard", type="primary",
                     use_container_width=True):

            try:
                admin_password = st.secrets.get("ADMIN_PASSWORD", "")
            except Exception:
                admin_password = ""

            if admin_password and hmac.compare_digest(
                password, admin_password
            ):
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("Incorrect password. Check your Cloud Secrets.")

    else:

        col1, col2 = st.columns([4, 1])

        with col1:
            st.success("Welcome, Administrator!")

        with col2:
            if st.button("Logout", use_container_width=True):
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

        st.write("")

        a, b, c, d = st.columns(4)

        a.metric("Total Shares", total)
        b.metric("Files", files)
        c.metric("Shared Text", texts)
        d.metric("Expired", expired)

        st.divider()

        show_heading(
            "📁 Manage All Shares",
            "View and delete shared content."
        )

        if not records:
            st.info("No shares available yet.")

        for item in records:

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    if item[2] == "file":
                        st.markdown("**📄 " + str(item[3]) + "**")
                    else:
                        st.markdown("**📝 Shared Text**")

                    st.code(item[1])
                    st.caption("Created: " + item[6])

                    if is_expired(item[7]):
                        st.error("Expired")
                    elif item[7]:
                        st.caption("Expires: " + item[7])
                    else:
                        st.caption("Expiry: Never")

                with col2:

                    if st.button(
                        "🗑️ Delete",
                        key=f"admin_delete_{item[0]}",
                        use_container_width=True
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


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown("""
<div class="custom-footer">
    🔐 <strong>FileShare</strong>
    <br>
    Share files easily, securely, and beautifully.
    <br><br>
    Created by <strong>Faryad Ali</strong> · © 2026
</div>
""", unsafe_allow_html=True)
