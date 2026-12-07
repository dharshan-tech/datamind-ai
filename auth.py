
import traceback
import streamlit as st
from supabase import create_client


# Clean email input before sending it to Supabase
def clean_email(email):
    email = email.strip()

    # Handle email accidentally pasted as a Markdown link
    if email.startswith("[") and "](" in email:
        email = email[1:].split("](", 1)[0]

    return email.strip()


def get_supabase_client():
    """Create a Supabase client for the current Streamlit session."""

    if "supabase_client" not in st.session_state:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]

        st.session_state["supabase_client"] = create_client(
            url,
            key
        )

    return st.session_state["supabase_client"]


def create_user_database():
    # Supabase manages user accounts and profiles.
    return True


def register_user(user_id, email, password):
    try:
        email = clean_email(email)

        supabase = get_supabase_client()

        response = supabase.auth.sign_up({
            "email": email,
            "password": password,
            "options": {
                "data": {
                    "user_id": user_id.strip()
                }
            }
        })

        if response.user:
            return (
                True,
                "Account created successfully! "
                "Please verify your email before logging in."
            )

        return False, "Account creation could not be completed."

    except Exception:
        error_details = traceback.format_exc()

        return False, (
            "SUPABASE SIGNUP ERROR:\n\n"
            + error_details
        )


def login_user(email, password):
    try:
        email = clean_email(email)

        supabase = get_supabase_client()

        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        if response.user and response.session:
            st.session_state["supabase_user_id"] = (
                response.user.user_metadata.get("user_id", "")
            )

            st.session_state["supabase_email"] = response.user.email

            return True

        return False

    except Exception:
        st.session_state["login_error"] = traceback.format_exc()
        return False


def logout_user():
    try:
        supabase = get_supabase_client()
        supabase.auth.sign_out()

    finally:
        for key in [
            "supabase_user_id",
            "supabase_email",
            "supabase_client",
            "login_error"
        ]:
            st.session_state.pop(key, None)
