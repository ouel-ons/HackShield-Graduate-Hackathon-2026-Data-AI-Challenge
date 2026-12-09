"""Visual styling for the VeriClaim dashboard."""

import streamlit as st


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #0b1120;
            color: #e2e8f0;
        }

        [data-testid="stSidebar"] {
            background-color: #111827;
            border-right: 1px solid #243244;
        }

        .block-container {
            max-width: 1500px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        [data-testid="stMetric"] {
            background-color: #111c2e;
            border: 1px solid #26354a;
            border-radius: 12px;
            padding: 20px;
        }

        [data-testid="stMetricValue"] {
            color: #f1f5f9;
        }

        .stButton > button {
            border-radius: 8px;
            font-weight: 600;
        }

        .brand {
            font-size: 30px;
            font-weight: 800;
            letter-spacing: 3px;
            color: #38bdf8;
        }

        .brand-subtitle {
            font-size: 11px;
            letter-spacing: 2px;
            color: #94a3b8;
            margin-bottom: 24px;
        }

        .section-caption {
            color: #94a3b8;
            font-size: 13px;
        }

        h1, h2, h3 {
            color: #f1f5f9;
        }

        footer {
            visibility: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
