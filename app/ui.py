"""Shared presentation for the local retention dashboard."""

import base64
from html import escape
from pathlib import Path

import streamlit as st


@st.cache_data
def stylesheet(font_modified, css_modified):
    assets = Path(__file__).parent / "assets"
    font = base64.b64encode((assets / "Manrope.ttf").read_bytes()).decode()
    return f"<style>@font-face{{font-family:Manrope;src:url(data:font/ttf;base64,{font}) format('truetype');font-weight:200 800;font-display:swap;}}</style>" + (assets / "dashboard.css").read_text()


def apply_style():
    assets = Path(__file__).parent / "assets"
    st.html(stylesheet((assets / "Manrope.ttf").stat().st_mtime_ns,
                       (assets / "dashboard.css").stat().st_mtime_ns))


def header(title, description):
    st.markdown('<div class="workspace-bar"><span>Telco / Retention analytics</span><span class="dataset-tag">Historical dataset</span></div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="page-description">{escape(description)}</p>', unsafe_allow_html=True)


def metrics(items):
    """Render a responsive row of labeled, read-only measurements."""
    blocks = ''.join(
        f'<div class="measure"><span class="measure-label">{escape(label)}</span>'
        f'<strong>{escape(value)}</strong><span class="measure-detail">{escape(detail)}</span></div>'
        for label, value, detail in items
    )
    st.markdown(f'<div class="measure-row">{blocks}</div>', unsafe_allow_html=True)


def note(title, body):
    st.markdown(f'<div class="context-note"><strong>{escape(title)}</strong><p>{escape(body)}</p></div>', unsafe_allow_html=True)
