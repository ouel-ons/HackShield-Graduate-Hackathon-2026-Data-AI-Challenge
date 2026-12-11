"""VeriClaim enterprise insurance intelligence workspace."""

from datetime import UTC

import streamlit as st

from dashboard.analytics import (
    render_evidence_workspace,
    render_fraud,
    render_performance,
    render_portfolio,
    render_review,
)
from dashboard.client import APIError, VeriClaimClient
from dashboard.components import render_result
from dashboard.styles import (
    apply_styles,
    render_brand,
    render_header,
)

st.set_page_config(
    page_title="VeriClaim | Insurance Intelligence",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_styles()

client = VeriClaimClient()

if "results" not in st.session_state:
    st.session_state.results = {}

if "last_analysis" not in st.session_state:
    st.session_state.last_analysis = None


with st.sidebar:
    render_brand()

    try:
        health = client.health()

        if not health.get("pipeline_ready"):
            st.error("Processing engine unavailable")
            st.stop()

        st.markdown(
            '<div class="vc-online">● System operational</div>',
            unsafe_allow_html=True,
        )

    except APIError as exc:
        st.error("Backend disconnected")
        st.caption(str(exc))
        st.code("make api", language="bash")
        st.stop()

    st.divider()

    st.caption("WORKSPACE")

    page = st.radio(
        "Navigation",
        [
            "Command Center",
            "Claim Investigation",
            "Fraud Intelligence",
            "Evidence Explorer",
            "Review Queue",
            "Performance Lab",
            "System Architecture",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption("ENVIRONMENT")
    st.write("Local research prototype")
    st.caption("Synthetic claim data")

    st.divider()

    st.markdown("**DEEPCORE**")
    st.caption("HackShield Graduate Hackathon 2026")
    st.caption("Data & AI · VeriClaim v2.0")


try:
    claims = client.claims()
except APIError as exc:
    st.error(str(exc))
    st.stop()


def analyze_all() -> None:
    """Analyze registered claims through the existing API."""
    from datetime import datetime

    try:
        with st.spinner("Processing claim portfolio..."):
            payload = client.analyze_batch()

        st.session_state.results = {
            result["claim_id"]: result for result in payload["results"]
        }

        st.session_state.last_analysis = datetime.now(UTC).strftime(
            "%Y-%m-%d %H:%M UTC"
        )

        st.toast("Portfolio analysis completed")

    except APIError as exc:
        st.error(str(exc))


if page == "Command Center":
    render_header(
        "Workspace / Overview",
        "Claims intelligence",
        "Monitor insurance claims, coverage decisions and specialist investigations.",
    )

    left, right = st.columns([3, 1])

    with left:
        st.caption(f"{len(claims)} claims registered in the backend")

        if st.session_state.last_analysis:
            st.caption(f"Last analysis: {st.session_state.last_analysis}")

    with right:
        if st.button(
            "Analyze all claims",
            type="primary",
            use_container_width=True,
        ):
            analyze_all()

    results = list(st.session_state.results.values())

    if not results:
        st.subheader("Available claim registry")
        st.dataframe(
            claims,
            hide_index=True,
            use_container_width=True,
        )

    render_portfolio(results)


elif page == "Claim Investigation":
    render_header(
        "Workspace / Investigation",
        "Claim investigation",
        "Inspect individual claims, extracted evidence "
        "and evidence-grounded decisions.",
    )

    if not claims:
        st.info("No claims available.")
        st.stop()

    left, right = st.columns([3, 1])

    with left:
        selected = st.selectbox(
            "Claim identifier",
            [claim["claim_id"] for claim in claims],
        )

    with right:
        st.write("")
        run = st.button(
            "Run analysis",
            type="primary",
            use_container_width=True,
        )

    try:
        claim = client.claim(selected)

        with st.expander("Original claim dossier"):
            st.json(claim)

        if run:
            with st.spinner("Extracting and validating evidence..."):
                result = client.analyze(selected)

            st.session_state.results[selected] = result
            st.toast("Claim analysis completed")

        if selected in st.session_state.results:
            render_result(st.session_state.results[selected])
        else:
            st.info("Run the analysis to investigate this claim.")

    except APIError as exc:
        st.error(str(exc))


elif page == "Fraud Intelligence":
    render_header(
        "Intelligence / Risk",
        "Fraud intelligence",
        "Investigate risk indicators, rule weights and supporting evidence.",
    )

    render_fraud(list(st.session_state.results.values()))


elif page == "Evidence Explorer":
    render_header(
        "Intelligence / Traceability",
        "Evidence explorer",
        "Search and inspect validated multimodal evidence.",
    )

    render_evidence_workspace(list(st.session_state.results.values()))


elif page == "Review Queue":
    render_header(
        "Operations / Reviews",
        "Specialist review queue",
        "Prioritize unresolved claims and suspicious inconsistencies.",
    )

    if st.button("Refresh portfolio analysis"):
        analyze_all()

    render_review(list(st.session_state.results.values()))


elif page == "Performance Lab":
    render_header(
        "Research / Evaluation",
        "Performance laboratory",
        "Inspect measured benchmarks, robustness tests "
        "and experimental model performance.",
    )

    render_performance()


elif page == "System Architecture":
    render_header(
        "Engineering / Architecture",
        "System architecture",
        "Inspect the evidence-grounded processing pipeline.",
    )

    st.graphviz_chart(
        """
        digraph VeriClaim {
            rankdir=TB;
            bgcolor="transparent";
            nodesep=0.45;
            ranksep=0.55;

            node [
                shape=box,
                style="rounded,filled",
                fillcolor="#14233c",
                color="#3b82f6",
                fontcolor="#e2e8f0",
                fontname="Arial",
                margin="0.22,0.15"
            ];

            edge [
                color="#64748b",
                arrowsize=0.7
            ];

            Input [label="Incoming claim dossier"];
            Validation [label="Input validation"];
            Orchestrator [label="Deterministic orchestrator"];

            Form [label="Form agent"];
            Document [label="Document + OCR"];
            Vision [label="Vision interface"];
            Contract [label="BM25 contract retrieval"];

            Evidence [label="Evidence manager"];
            Fraud [label="Fraud scoring"];
            Audit [label="Consistency audit"];

            Store [
                label="Validated EvidenceStore",
                fillcolor="#1e3a5f"
            ];

            Arbiter [label="Blind arbiter"];
            Citations [label="Citation validation"];

            Automatic [
                label="Automatic decision",
                color="#34d399"
            ];

            Human [
                label="Human review",
                color="#fbbf24"
            ];

            Risk [
                label="Fraud review",
                color="#f87171"
            ];

            Input -> Validation -> Orchestrator;

            Orchestrator -> Form;
            Orchestrator -> Document;
            Orchestrator -> Vision;
            Orchestrator -> Contract;

            {rank=same; Form; Document; Vision; Contract;}

            Form -> Evidence;
            Document -> Evidence;
            Vision -> Evidence;
            Contract -> Evidence;

            Evidence -> Fraud;
            Evidence -> Audit;
            Evidence -> Store;
            Fraud -> Store;
            Audit -> Store;

            Store -> Arbiter -> Citations;

            Citations -> Automatic;
            Citations -> Human;
            Citations -> Risk;

            {rank=same; Automatic; Human; Risk;}
        }
        """,
        use_container_width=True,
    )

    left, right = st.columns(2)

    with left, st.container(border=True):
        st.subheader("Engineering properties")
        st.markdown(
            """
                - Deterministic orchestration
                - Validated evidence schema
                - Evidence-only arbitration interface
                - Traceable decision citations
                - Explainable risk indicators
                - Observable processing failures
                """
        )

    with right, st.container(border=True):
        st.subheader("Current limitations")
        st.markdown(
            """
                - Synthetic SVG evidence extraction
                - No active trained raster damage model
                - Uncalibrated heuristic risk scoring
                - Local synthetic claim registry
                - No persistent reviewer workflow
                - No production authentication
                """
        )
