"""Reusable, polished page introduction used across PrepPilot."""
import streamlit as st


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    with st.container(key="pp-page-hero"):
        st.caption(eyebrow)
        st.title(title)
        st.markdown(subtitle)
