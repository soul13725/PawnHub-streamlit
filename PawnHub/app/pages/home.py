import streamlit as st


def render() -> None:
    st.title("PawnHub")
    st.caption("A modern chess platform built with Python + Streamlit")
    st.markdown(
        """
### Play. Train. Improve.

- Real-time style gameplay workflows in Streamlit
- Multi-level bot opponents with ELO-like skill tuning
- Training coach that explains mistakes
- Puzzle drills, analytics, and profile tracking
        """
    )
