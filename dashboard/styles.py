"""Enterprise visual design system for VeriClaim."""

import streamlit as st


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --background: #080f1e;
            --surface: #111c2e;
            --border: #223149;
            --primary: #3b82f6;
            --muted: #94a3b8;
            --text: #e2e8f0;
        }

        .stApp {
            background: var(--background);
            color: var(--text);
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        .block-container {
            max-width: 1600px;
            padding: 2rem 2.5rem 4rem;
        }

        [data-testid="stSidebar"] {
            background: #0d1627;
            border-right: 1px solid var(--border);
        }

        [data-testid="stSidebar"] .block-container {
            padding-top: 2rem;
        }

        [data-testid="stSidebar"] label {
            padding: 8px 10px;
            border-radius: 7px;
            transition: background 0.2s;
        }

        [data-testid="stSidebar"] label:hover {
            background: #172640;
        }

        [data-testid="stMetric"] {
            background: linear-gradient(
                145deg, #142137, #101a2b
            );
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px;
            min-height: 120px;
        }

        [data-testid="stMetricLabel"] {
            color: var(--muted);
        }

        [data-testid="stMetricValue"] {
            color: #f8fafc;
            font-weight: 700;
            font-size: 1.8rem;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--border);
            border-radius: 12px;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border);
            border-radius: 10px;
            overflow: hidden;
        }

        [data-testid="stExpander"] {
            background: #111c2e;
            border-radius: 8px;
        }

        .stButton button,
        .stDownloadButton button {
            border-radius: 8px;
            font-weight: 600;
            min-height: 42px;
            transition: all 0.2s ease;
        }

        .stButton button:hover {
            border-color: #60a5fa;
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 16px;
            border-bottom: 1px solid var(--border);
        }

        .stTabs [data-baseweb="tab"] {
            padding: 12px 4px;
            font-weight: 500;
        }

        h1, h2, h3 {
            color: #f1f5f9;
            letter-spacing: -0.5px;
        }

        .vc-brand {
            font-size: 28px;
            font-weight: 800;
            letter-spacing: -1px;
            color: #f8fafc;
        }

        .vc-brand span {
            color: #60a5fa;
        }

        .vc-subtitle {
            color: #94a3b8;
            font-size: 10px;
            letter-spacing: 2px;
            margin-top: 5px;
            margin-bottom: 28px;
        }

        .vc-eyebrow {
            color: #60a5fa;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 2px;
            text-transform: uppercase;
        }

        .vc-hero {
            padding: 28px;
            border: 1px solid #253b5c;
            border-radius: 14px;
            background: linear-gradient(
                115deg, #142a4d, #101b30 65%, #111c2e
            );
            margin-bottom: 20px;
        }

        .vc-hero h1 {
            font-size: 32px;
            margin: 8px 0;
        }

        .vc-hero p {
            color: #a8b8cf;
            margin: 0;
            font-size: 14px;
        }

        .vc-online {
            display: inline-block;
            color: #34d399;
            background: #34d39912;
            border: 1px solid #34d39930;
            padding: 7px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }

        footer {
            visibility: hidden;
        }

        @media (max-width: 768px) {
            .block-container {
                padding: 1rem;
            }

            .vc-hero {
                padding: 18px;
            }

            .vc-hero h1 {
                font-size: 24px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand() -> None:
    st.markdown(
        """
        <div class="vc-brand">◈ Veri<span>Claim</span></div>
        <div class="vc-subtitle">
            INSURANCE INTELLIGENCE
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header(
    section: str,
    title: str,
    description: str,
) -> None:
    """Render a page header using trusted static application text."""
    from html import escape

    st.markdown(
        f"""
        <div class="vc-hero">
            <div class="vc-eyebrow">{escape(section)}</div>
            <h1>{escape(title)}</h1>
            <p>{escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
