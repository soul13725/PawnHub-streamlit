import streamlit as st

from backend.services.auth_service import login, signup


def render_auth_panel(db) -> None:
    st.sidebar.markdown("### Account")
    user = st.session_state.get("auth_user")

    if user:
        st.sidebar.success(f"Logged in as {user['username']}")
        if st.sidebar.button("Logout", use_container_width=True):
            st.session_state.auth_user = None
            st.session_state.auth_token = None
            st.rerun()
        return

    tab_login, tab_signup = st.sidebar.tabs(["Login", "Sign Up"])

    with tab_login:
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login", key="login_button", use_container_width=True):
            try:
                user_obj, token = login(db, username, password)
                st.session_state.auth_user = {"id": user_obj.id, "username": user_obj.username}
                st.session_state.auth_token = token
                st.sidebar.success("Login successful")
                st.rerun()
            except ValueError as exc:
                st.sidebar.error(str(exc))

    with tab_signup:
        username = st.text_input("New username", key="signup_username")
        password = st.text_input("New password", type="password", key="signup_password")
        if st.button("Create account", key="signup_button", use_container_width=True):
            try:
                user_obj = signup(db, username, password)
                st.sidebar.success(f"Created account for {user_obj.username}")
            except ValueError as exc:
                st.sidebar.error(str(exc))
