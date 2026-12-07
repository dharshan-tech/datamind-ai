
import streamlit as st
import database
import pandas as pd
import auth
import tempfile
import os
import sqlite3
import re
import pymysql
from google import genai


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="DataMind AI",
    page_icon="🧠",
    layout="wide"
)


# ==================================================
# CUSTOM DESIGN
# ==================================================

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

.stTextInput input,
.stTextArea textarea {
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


# ==================================================
# AI DATABASE FUNCTIONS
# ==================================================

def get_database_connection(opened_database):

    if opened_database["type"] == "sqlite":

        db_path = opened_database["path"]

        if not os.path.exists(db_path):
            raise FileNotFoundError(
                "Database file is no longer available. "
                "Please open the saved database again."
            )

        connection = sqlite3.connect(db_path)

    else:

        connection = sqlite3.connect(":memory:")

        opened_database["data"].to_sql(
            "data",
            connection,
            index=False,
            if_exists="replace"
        )

    connection.execute("PRAGMA query_only = ON")

    return connection


def get_database_schema(connection):

    cursor = connection.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)

    tables = cursor.fetchall()

    schema = []
    allowed_tables = []

    for table in tables:

        table_name = table[0]
        allowed_tables.append(table_name)

        safe_table_name = table_name.replace('"', '""')

        cursor.execute(
            f'PRAGMA table_info("{safe_table_name}")'
        )

        columns = cursor.fetchall()

        column_names = [
            column[1] for column in columns
        ]

        schema.append(
            f"Table: {table_name}\n"
            f"Columns: {', '.join(column_names)}"
        )

    return "\n\n".join(schema), allowed_tables


def generate_sql(question, schema):

    api_key = st.secrets["GEMINI_API_KEY"]

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are an expert SQLite database assistant.

Your task is to convert the user's question into ONE SQLite SELECT query.

DATABASE SCHEMA:
{schema}

USER QUESTION:
{question}

RULES:
1. Return only one valid SQLite SELECT query.
2. Do not return explanations or Markdown.
3. Never generate INSERT, UPDATE, DELETE, DROP, ALTER,
   CREATE, ATTACH, DETACH or other modifying commands.
4. Use only the tables and columns in the provided schema.
5. Do not invent table names or column names.
6. Use SQLite-compatible SQL.
7. Do not include multiple SQL statements.
8. If the question cannot be answered using this schema,
   return SELECT 'The requested information is not available
   in this database.' AS message;

Return only the SQL query.
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    if not response.text:
        raise ValueError("AI could not generate a database query.")

    sql = response.text.strip()

    sql = re.sub(
        r"^```(?:sql)?\s*",
        "",
        sql,
        flags=re.IGNORECASE
    )

    sql = re.sub(r"\s*```$", "", sql)

    return sql.strip()


def validate_sql(sql):

    sql = sql.strip()

    sql = sql.rstrip(";").strip()

    if ";" in sql:
        raise ValueError("Multiple SQL statements are not allowed.")

    if not re.match(r"^SELECT\b", sql, re.IGNORECASE):
        raise ValueError("Only read-only SELECT queries are allowed.")

    if "--" in sql or "/*" in sql or "*/" in sql:
        raise ValueError("SQL comments are not allowed.")

    forbidden_words = [
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "ATTACH",
        "DETACH",
        "REPLACE",
        "VACUUM",
        "PRAGMA",
        "REINDEX",
        "ANALYZE",
        "BEGIN",
        "COMMIT",
        "ROLLBACK"
    ]

    for word in forbidden_words:

        pattern = r"\b" + word + r"\b"

        if re.search(pattern, sql, re.IGNORECASE):
            raise ValueError(
                "This query contains a restricted SQL command."
            )

    return sql


def execute_sql(connection, sql, allowed_tables):

    sql = validate_sql(sql)

    def read_only_authorizer(
        action,
        arg1,
        arg2,
        database_name,
        trigger_name
    ):

        allowed_actions = [
            sqlite3.SQLITE_SELECT,
            sqlite3.SQLITE_READ,
            sqlite3.SQLITE_FUNCTION
        ]

        if hasattr(sqlite3, "SQLITE_RECURSIVE"):
            allowed_actions.append(sqlite3.SQLITE_RECURSIVE)

        if action not in allowed_actions:
            return sqlite3.SQLITE_DENY

        if action == sqlite3.SQLITE_READ:

            if arg1 not in allowed_tables:
                return sqlite3.SQLITE_DENY

        return sqlite3.SQLITE_OK

    connection.set_authorizer(read_only_authorizer)

    cursor = connection.execute(sql)

    columns = [
        item[0]
        for item in (cursor.description or [])
    ]

    rows = cursor.fetchmany(200)

    result = pd.DataFrame(rows, columns=columns)

    return result


# ==================================================
# TIDB CLOUD CONNECTION
# ==================================================

def connect_to_tidb():

    connection = pymysql.connect(
        host=st.secrets["TIDB_HOST"],
        port=int(st.secrets["TIDB_PORT"]),
        user=st.secrets["TIDB_USER"],
        password=st.secrets["TIDB_PASSWORD"],
        database=st.secrets["TIDB_DATABASE"],
        ssl_ca=st.secrets["TIDB_CA_PATH"],
        ssl_verify_cert=True,
        ssl_verify_identity=True,
        connect_timeout=15
    )

    return connection


# ==================================================
# INITIALIZE AUTHENTICATION
# ==================================================

auth.create_user_database()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False


# ==================================================
# LOGIN AND SIGNUP PAGE
# ==================================================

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


# ==================================================
# GET CURRENT SUPABASE USER UUID
# ==================================================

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


# ==================================================
# LOGOUT
# ==================================================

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

        for key in [
            "user_id",
            "opened_saved_database",
            "opened_saved_name",
            "ai_result",
            "ai_question",
            "ai_result_database"
        ]:
            st.session_state.pop(key, None)

        st.rerun()


# ==================================================
# MAIN DASHBOARD
# ==================================================

st.title("🧠 DataMind AI")

st.subheader("Your Universal AI Database Assistant")

st.write(
    "Connect your database, ask questions "
    "and retrieve the information you need."
)

st.success("Welcome to DataMind AI!")

st.divider()


# ==================================================
# FEATURES
# ==================================================

st.header("🚀 What You Can Do")

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("📂 Upload Database")
    st.write("Upload CSV, Excel or SQLite files.")

with col2:
    st.subheader("🔗 Connect Database")
    st.write("Connect to a live TiDB/MySQL database.")

with col3:
    st.subheader("💬 AI Assistant")
    st.write("Ask questions in natural language.")

st.divider()


# ==================================================
# CONNECT TO TIDB CLOUD
# ==================================================

st.header("🔗 Connect to Live Database")

st.write(
    "Test your connection to your TiDB Cloud database."
)

if st.button("🔌 Test TiDB Connection"):

    try:

        with st.spinner("Connecting to TiDB Cloud..."):

            connection = connect_to_tidb()

            try:

                cursor = connection.cursor()

                cursor.execute("SELECT VERSION()")

                version = cursor.fetchone()

            finally:

                connection.close()

        st.success("Successfully connected to TiDB Cloud!")

        st.write("TiDB Server Version:", version[0])

    except Exception as e:

        st.error("TiDB connection failed.")

        st.caption(str(e))

st.divider()


# ==================================================
# DATABASE UPLOAD
# ==================================================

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


# ==================================================
# PREVIEW UPLOADED FILE
# ==================================================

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


# ==================================================
# MY SAVED DATABASES
# ==================================================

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

                st.session_state.pop("ai_result", None)
                st.session_state.pop("ai_question", None)
                st.session_state.pop("ai_result_database", None)

        # --------------------------------------------------
        # DISPLAY OPENED DATABASE
        # --------------------------------------------------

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

            # ==================================================
            # AI DATABASE ASSISTANT
            # ==================================================

            st.divider()

            st.header("💬 Ask DataMind AI")

            st.write(
                "Ask questions about the database you just opened. "
                "For example: Which employee has the highest salary?"
            )

            with st.form("ai_question_form"):

                user_question = st.text_input(
                    "Ask your database question",
                    placeholder="Example: Show the top 5 customers"
                )

                ask_button = st.form_submit_button(
                    "✨ Ask AI"
                )

            if ask_button:

                if not user_question.strip():

                    st.warning("Please enter a question.")

                else:

                    try:

                        with st.spinner(
                            "DataMind AI is analysing your database..."
                        ):

                            connection = get_database_connection(opened)

                            try:

                                schema, allowed_tables = (
                                    get_database_schema(connection)
                                )

                                if not allowed_tables:
                                    raise ValueError(
                                        "No readable tables were found."
                                    )

                                generated_sql = generate_sql(
                                    user_question,
                                    schema
                                )

                                result = execute_sql(
                                    connection,
                                    generated_sql,
                                    allowed_tables
                                )

                            finally:

                                connection.close()

                        st.session_state["ai_result"] = result
                        st.session_state["ai_question"] = user_question
                        st.session_state["ai_result_database"] = (
                            selected_saved_file
                        )

                    except Exception as e:

                        st.session_state.pop("ai_result", None)

                        st.error(
                            "I couldn't answer that question. "
                            "Please check your question or try again."
                        )

                        st.caption(str(e))

            # --------------------------------------------------
            # DISPLAY AI RESULT
            # --------------------------------------------------

            if (
                "ai_result" in st.session_state
                and st.session_state.get("ai_result_database")
                == selected_saved_file
            ):

                st.subheader("🤖 DataMind AI Result")

                st.write(
                    f"**Your question:** "
                    f"{st.session_state['ai_question']}"
                )

                result = st.session_state["ai_result"]

                if result.empty:

                    st.info("No matching records were found.")

                else:

                    st.success(
                        f"Found {len(result)} result row(s)."
                    )

                    st.dataframe(
                        result,
                        use_container_width=True
                    )

                    if len(result) == 200:
                        st.caption(
                            "Showing the first 200 rows. "
                            "Refine your question for a smaller result."
                        )

    else:

        st.info(
            "You haven't saved any databases yet. "
            "Upload your first database above."
        )

except Exception as e:

    st.error("Unable to open your saved databases.")
    st.error(str(e))
