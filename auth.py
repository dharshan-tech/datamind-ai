import traceback
import streamlit as st
from supabase import create_client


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
    # User accounts are managed by Supabase.
    return True


def get_error_details(error):
    """Extract the original error for debugging."""

    original = error.__cause__ or error.__context__

    if original:
        return (
            f"{type(original).__name__}: {str(original)}"
        )

    return f"{type(error).__name__}: {str(error)}"


def register_user(user_id, email, password):

    try:
        supabase = get_supabase_client()

        response = supabase.auth.sign_up({
            "email": email.strip(),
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

    except Exception as e:

        details = get_error_details(e)

        return False, f"Signup error: {details}"


def login_user(email, password):

    try:
        supabase = get_supabase_client()

        response = supabase.auth.sign_in_with_password({
            "email": email.strip(),
            "password": password
        })

        if response.user and response.session:

            st.session_state["supabase_user_id"] = (
                response.user.user_metadata.get("user_id", "")
            )

            st.session_state["supabase_email"] = response.user.email

            return True

        return False

    except Exception as e:

        st.session_state["login_error"] = get_error_details(e)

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
