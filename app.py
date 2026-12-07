
import streamlit as st
import database
import pandas as pd
import auth
import tempfile
import os

st.set_page_config(
    page_title="DataMind AI",
    page_icon="🧠",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #080817 0%, #171044 45%, #092b46 100%
    );
}

h1 {
    color: #a78bfa !important;
    font-size: 42px !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #e0e7ff !important;
}

[data-testid="stForm"] {
    background: rgba(255, 255, 255, 0.07);
    padding: 30px;
    border: 1px solid rgba(167, 139, 250, 0.35);
    border-radius: 18px;
    box-shadow: 0 8px 35px rgba(0, 0, 0, 0.3);
}

.stTextInput input {
    background-color: #17172e !important;
    color: white !important;
    border: 1px solid #6554a4 !important;
    border-radius: 10px !important;
}

.stButton button,
.stFormSubmitButton button {
    background: linear-gradient(90deg, #7c3aed, #2563eb) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: bold !important;
    padding: 10px 20px !important;
}

.stTabs [data-baseweb="tab"] {
    color: #c4b5fd !important;
    font-weight: bold;
}

.stTabs [aria-selected="true"] {
    color: #38bdf8 !important;
}

label, p {
    color: #e2e8f0 !important;
}

[data-testid="stSidebar"] .user-info,
[data-testid="stSidebar"] .user-info p {
    color: #000000 !important;
    font-weight: 700 !important;
}

[data-testid="stAlert"],
[data-testid="stAlert"] p,
[data-testid="stAlert"] div {
    color: #000000 !important;
}

[data-testid="stFileUploader"],
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] section,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] small {
    color: #000000 !important;
}

[data-testid="stFileUploader"] button,
[data-testid="stFileUploader"] button p,
[data-testid="stFileUploader"] button span {
    color: #000000 !important;
    opacity: 1 !important;
}

[data-testid="stFileUploader"] button {
    background-color: #ffffff !important;
}
</style>
""", unsafe_allow_html=True)


# INITIALIZE AUTHENTICATION
auth.create_user_database()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False


# LOGIN AND SIGNUP PAGE
if not st.session_state.logged_in:

    st.markdown(
        "<h1 style='text-align:center;'>🧠 DataMind AI</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center;'>"
        "Your Intelligent Database Assistant"
        "</p>",
        unsafe_allow_html=True
    )

    st.subheader("Welcome! Please Login or Sign Up")

    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

    with login_tab:

        with st.form("login_form"):

            st.subheader("Login to your account")

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button("Login")

            if login_button:

                if not email.strip() or not password:
                    st.error("Please enter your email and password.")

                elif auth.login_user(email.strip(), password):

                    st.session_state.logged_in = True
                    st.session_state.user_id = (
                        st.session_state.get("supabase_user_id", "")
                    )

                    st.rerun()

                else:
                    st.error(
                        "Login failed. Check your email and password."
                    )

    with signup_tab:

        with st.form("signup_form"):

            st.subheader("Create a new account")

            new_user_id = st.text_input("Create User ID")
            new_email = st.text_input("Email Address")

            new_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_button = st.form_submit_button("Create Account")

            if signup_button:

                if (
                    not new_user_id.strip()
                    or not new_email.strip()
                    or not new_password
                    or not confirm_password
                ):
                    st.error("Please fill in all fields.")

                elif len(new_password) < 8:
                    st.error("Password must contain at least 8 characters.")

                elif new_password != confirm_password:
                    st.error("Passwords do not match.")

                else:

                    success, message = auth.register_user(
                        new_user_id.strip(),
                        new_email.strip(),
                        new_password
                    )

                    if success:
                        st.success(
                            "Account created successfully! "
                            "You can now log in."
                        )
                    else:
                        st.error(message)

    st.stop()


# GET CURRENT SUPABASE USER UUID
supabase = auth.get_supabase_client()

try:
    current_user_response = supabase.auth.get_user()
    current_user = current_user_response.user

    if not current_user:
        st.error("Your session has expired. Please log in again.")
        st.stop()

    auth_uuid = str(current_user.id)

except Exception:
    st.error("Could not verify your account. Please log in again.")
    st.stop()


# LOGOUT
with st.sidebar:

    st.markdown(
        f"""
        <div class="user-info">
            <p>Logged in as: {st.session_state.user_id}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button("Logout"):

        auth.logout_user()

        st.session_state.logged_in = False
        st.session_state.pop("user_id", None)

        st.rerun()


# MAIN DASHBOARD
st.title("🧠 DataMind AI")

st.subheader("Your Universal AI Database Assistant")

st.write(
    "Connect your database, ask questions "
    "and retrieve the information you need."
)

st.success("Welcome to DataMind AI!")

st.divider()


# FEATURES
st.header("🚀 What You Can Do")

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("📂 Upload Database")
    st.write("Upload CSV, Excel or SQLite files.")

with col2:
    st.subheader("🔗 Connect Database")
    st.write("Connect your existing database.")

with col3:
    st.subheader("💬 AI Assistant")
    st.write("Ask questions in natural language.")

st.divider()


# DATABASE UPLOAD
st.header("📂 Upload Your Database")

uploaded_file = st.file_uploader(
    "Choose a CSV, Excel or SQLite file",
    type=["csv", "xlsx", "db", "sqlite"],
    key="database_uploader"
)

if uploaded_file is not None:

    file_name = os.path.basename(uploaded_file.name)

    st.write(f"Selected file: **{file_name}**")

    if st.button("Save Database to My Account"):

        try:
            storage_path = f"{auth_uuid}/{file_name}"

            file_options = {
                "content-type": (
                    uploaded_file.type
                    or "application/octet-stream"
                ),
                "upsert": "true"
            }

            supabase.storage.from_("user-databases").upload(
                path=storage_path,
                file=uploaded_file.getvalue(),
                file_options=file_options
            )

            st.success(
                f"{file_name} saved successfully to your cloud storage!"
            )

        except Exception as e:
            st.error("Could not save the database to cloud storage.")
            st.error(str(e))


# PREVIEW UPLOADED FILE
if uploaded_file is not None:

    file_name = uploaded_file.name.lower()

    try:

        if file_name.endswith(".csv"):

            data = database.load_csv(uploaded_file)

            st.subheader("Database Preview")
            st.dataframe(data)

        elif file_name.endswith(".xlsx"):

            data = database.load_excel(uploaded_file)

            st.subheader("Database Preview")
            st.dataframe(data)

        elif file_name.endswith((".db", ".sqlite")):

            with tempfile.NamedTemporaryFile(
                suffix=".db",
                delete=False
            ) as temp_file:

                temp_file.write(uploaded_file.getvalue())
                temp_path = temp_file.name

            try:
                tables = database.load_sqlite(temp_path)

                st.subheader("Available Tables")
                st.write(tables)

                if tables:

                    selected_table = st.selectbox(
                        "Select a table",
                        tables
                    )

                    table_data = database.get_table_data(
                        temp_path,
                        selected_table
                    )

                    st.dataframe(table_data)

            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

    except Exception as e:
        st.error("Unable to preview this file.")
        st.error(str(e))



# ==========================================
# MY SAVED DATABASES
# ==========================================

st.divider()
st.header("☁️ My Saved Databases")

try:

    saved_files = database.list_saved_files(
        supabase,
        auth_uuid
    )

    if saved_files:

        st.success(f"You have {len(saved_files)} saved file(s).")

        selected_saved_file = st.selectbox(
            "Select a saved database",
            saved_files,
            key="saved_database_selector"
        )

        if st.button("📂 Open Saved Database"):

            with st.spinner("Opening your saved database..."):

                file_bytes = database.download_saved_file(
                    supabase,
                    auth_uuid,
                    selected_saved_file
                )

                opened_database = database.open_saved_database(
                    selected_saved_file,
                    file_bytes
                )

                st.session_state["opened_saved_database"] = (
                    opened_database
                )

                st.session_state["opened_saved_name"] = (
                    selected_saved_file
                )

        # DISPLAY OPENED DATABASE

        if (
            "opened_saved_database" in st.session_state
            and st.session_state.get("opened_saved_name")
            == selected_saved_file
        ):

            opened = st.session_state["opened_saved_database"]

            st.divider()

            st.subheader(
                f"📊 Opened: {selected_saved_file}"
            )

            if opened["type"] in ["csv", "excel"]:

                st.dataframe(
                    opened["data"],
                    use_container_width=True
                )

            elif opened["type"] == "sqlite":

                tables = opened["tables"]

                if tables:

                    st.write("Available Tables:")

                    selected_table = st.selectbox(
                        "Choose a table to view",
                        tables,
                        key="saved_sqlite_table"
                    )

                    table_data = database.get_table_data(
                        opened["path"],
                        selected_table
                    )

                    st.dataframe(
                        table_data,
                        use_container_width=True
                    )

                else:
                    st.warning("No tables found in this database.")

    else:

        st.info(
            "You haven't saved any databases yet. "
            "Upload your first database above."
        )

except Exception as e:

    st.error("Unable to open your saved databases.")
    st.error(str(e))
