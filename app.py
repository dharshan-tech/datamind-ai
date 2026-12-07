import streamlit as st
import database
import pandas as pd
import auth

st.set_page_config(
    page_title="DataMind AI",
    page_icon="🧠",
    layout="wide"
)

st.markdown("""
<style>

/* Main background */
.stApp {
    background: linear-gradient(
        135deg,
        #080817 0%,
        #171044 45%,
        #092b46 100%
    );
}

/* Main heading */
h1 {
    color: #a78bfa !important;
    font-size: 42px !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #e0e7ff !important;
}

/* Login and signup forms */
[data-testid="stForm"] {
    background: rgba(255, 255, 255, 0.07);
    padding: 30px;
    border: 1px solid rgba(167, 139, 250, 0.35);
    border-radius: 18px;
    box-shadow: 0 8px 35px rgba(0, 0, 0, 0.3);
}

/* Input fields */
.stTextInput input {
    background-color: #17172e !important;
    color: white !important;
    border: 1px solid #6554a4 !important;
    border-radius: 10px !important;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button {
    background: linear-gradient(90deg, #7c3aed, #2563eb) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: bold !important;
    padding: 10px 20px !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    color: #c4b5fd !important;
    font-weight: bold;
}

.stTabs [aria-selected="true"] {
    color: #38bdf8 !important;
}

/* Labels */
label, p {
    color: #e2e8f0 !important;
}

/* Logged-in username in sidebar */
[data-testid="stSidebar"] .user-info,
[data-testid="stSidebar"] .user-info p {
    color: #000000 !important;
    font-weight: 700 !important;
}
/* Welcome success message - black text */
[data-testid="stAlert"],
[data-testid="stAlert"] p,
[data-testid="stAlert"] div {
    color: #000000 !important;
}

/* Database upload text - black */
[data-testid="stFileUploader"],
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] section,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] small {
    color: #000000 !important;
}

/* Upload button text */
[data-testid="stFileUploader"] button,
[data-testid="stFileUploader"] button p,
[data-testid="stFileUploader"] button span {
    color: #000000 !important;
    opacity: 1 !important;
}

/* Upload button background */
[data-testid="stFileUploader"] button {
    background-color: #ffffff !important;
}
</style>
""", unsafe_allow_html=True)


# Initialize authentication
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

    # LOGIN
    with login_tab:

        with st.form("login_form"):

            st.subheader("Login to your account")

            user_id = st.text_input("User ID")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button("Login")

            if login_button:

                if auth.login_user(user_id.strip(), password):

                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id.strip()

                    st.rerun()

                else:
                    st.error("Invalid User ID or Password")

    # SIGN UP
    with signup_tab:

        with st.form("signup_form"):

            st.subheader("Create a new account")

            new_user_id = st.text_input("Create User ID")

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

                if not new_user_id.strip() or not new_password:
                    st.error("Please fill in all fields.")

                elif len(new_password) < 8:
                    st.error("Password must contain at least 8 characters.")

                elif new_password != confirm_password:
                    st.error("Passwords do not match.")

                else:

                    success, message = auth.register_user(
                        new_user_id.strip(),
                        new_password
                    )

                    if success:
                        st.success(message + " Please login.")

                    else:
                        st.error(message)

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

        st.session_state.logged_in = False
        st.session_state.pop("user_id", None)

        st.rerun()


# DASHBOARD BACKGROUND
st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #080817, #171044, #092b46
    );
    color: white;
}
</style>
""", unsafe_allow_html=True)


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
    type=["csv", "xlsx", "db", "sqlite"]
)

if uploaded_file is not None:

    file_name = uploaded_file.name

    st.success(f"Uploaded: {file_name}")

    if file_name.endswith(".csv"):

        data = database.load_csv(uploaded_file)

        st.subheader("Database Preview")
        st.dataframe(data)

    elif file_name.endswith(".xlsx"):

        data = database.load_excel(uploaded_file)

        st.subheader("Database Preview")
        st.dataframe(data)

    elif file_name.endswith((".db", ".sqlite")):

        import sqlite3

        connection = sqlite3.connect(":memory:")

        connection.executescript(
            uploaded_file.getvalue().decode("utf-8")
        ) if False else None

        with open("uploaded_database.db", "wb") as f:
            f.write(uploaded_file.getvalue())

        tables = database.load_sqlite("uploaded_database.db")

        st.subheader("Available Tables")
        st.write(tables)

        if tables:

            selected_table = st.selectbox(
                "Select a table",
                tables
            )

            table_data = database.get_table_data(
                "uploaded_database.db",
                selected_table
            )

            st.dataframe(table_data)
