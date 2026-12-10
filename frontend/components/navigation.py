"""Consistent left-side app navigation for PrepPilot."""
import streamlit as st


def render_navigation(active: str) -> None:
    """Render the product menu and appearance control in the sidebar."""
    pages = [
        ("home", "Home.py", "⌂", "Dashboard"),
        ("coach", "pages/1_Coach_Session.py", "✦", "Coach Session"),
        ("profile", "pages/2_My_Profile.py", "◉", "Profile"),
        ("evidence", "pages/3_Learning_Evidence.py", "↗", "Learning Evidence"),
    ]
    with st.sidebar:
        st.markdown(
            '<div class="pp-sidebar-brand"><span class="pp-brand-mark">P</span>'
            '<span><strong>PrepPilot</strong><small>INTERVIEW COACH</small></span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="pp-sidebar-section">WORKSPACE</div>', unsafe_allow_html=True)
        for key, page, icon, label in pages:
            if key == active:
                st.markdown(f'<div class="pp-sidebar-active"><span>{icon}</span>{label}</div>', unsafe_allow_html=True)
            else:
                st.page_link(page, label=f"{icon}  {label}")
        st.divider()
        st.toggle("Dark mode", key="preppilot_dark_mode")
