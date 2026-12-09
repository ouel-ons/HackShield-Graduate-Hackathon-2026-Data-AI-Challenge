"""DeepCore VeriClaim investigation dashboard."""

import json

import streamlit as st

from dashboard.client import APIError, VeriClaimClient
from dashboard.components import (
    render_claim_table,
    render_latency_chart,
    render_metrics,
    render_result,
    render_routing_chart,
)
from dashboard.styles import apply_styles

st.set_page_config(
    page_title="DeepCore | VeriClaim",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_styles()

client = VeriClaimClient()

if "results" not in st.session_state:
    st.session_state.results = {}

with st.sidebar:
    st.markdown(
        '<div class="brand">DEEPCORE</div>'
        '<div class="brand-subtitle">'
        "VERICLAIM INTELLIGENCE PLATFORM"
        "</div>",
        unsafe_allow_html=True,
    )

    try:
        health = client.health()

        if health["pipeline_ready"]:
            st.success("Backend connected")
        else:
            st.error("Pipeline unavailable")
            st.stop()

    except APIError as exc:
        st.error("Backend disconnected")
        st.caption(str(exc))
        st.code("make api", language="bash")
        st.stop()

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Claim investigation",
            "Review queue",
            "System architecture",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption("HackShield Graduate Hackathon 2026")
    st.caption("Data & AI Track · Team DeepCore")
    st.caption("Synthetic-data research prototype")


try:
    claims = client.claims()

except APIError as exc:
    st.error(str(exc))
    st.stop()


def analyze_all() -> None:
    """Process the available synthetic claims."""

    try:
        with st.spinner("Processing claims..."):
            payload = client.analyze_batch()

        st.session_state.results = {
            result["claim_id"]: result for result in payload["results"]
        }

    except APIError as exc:
        st.error(str(exc))


if page == "Overview":
    st.title("Claims intelligence")
    st.caption("Evidence-grounded insurance claim processing")

    if st.button(
        "Analyze all claims",
        type="primary",
    ):
        analyze_all()

    results = list(st.session_state.results.values())

    if not results:
        st.info("Run the analysis to populate the dashboard.")

        st.dataframe(
            claims,
            hide_index=True,
            use_container_width=True,
        )

    else:
        render_metrics(results)

        left, right = st.columns(2)

        with left:
            render_routing_chart(results)

        with right:
            render_latency_chart(results)

        st.subheader("Claim portfolio")
        render_claim_table(results)

        st.download_button(
            "Export portfolio results",
            data=json.dumps(results, indent=2),
            file_name="vericlaim-results.json",
            mime="application/json",
        )


elif page == "Claim investigation":
    st.title("Claim investigation")

    selected = st.selectbox(
        "Select claim",
        options=[claim["claim_id"] for claim in claims],
    )

    if selected:
        try:
            claim = client.claim(selected)

            with st.expander("Original claim declaration"):
                st.json(claim)

            if st.button(
                "Run claim analysis",
                type="primary",
            ):
                with st.spinner("Extracting and validating evidence..."):
                    result = client.analyze(selected)

                st.session_state.results[selected] = result

            if selected in st.session_state.results:
                render_result(st.session_state.results[selected])

        except APIError as exc:
            st.error(str(exc))


elif page == "Review queue":
    st.title("Specialist review queue")

    st.caption("Claims requiring human assessment or additional evidence.")

    if st.button("Refresh claim analysis"):
        analyze_all()

    results = list(st.session_state.results.values())

    pending = [
        result
        for result in results
        if result.get("decision") is None or result["decision"]["needs_human_review"]
    ]

    columns = st.columns(3)

    columns[0].metric(
        "Pending reviews",
        len(pending),
    )

    columns[1].metric(
        "Human review",
        sum(
            (item.get("decision") or {}).get("route") == "human_review"
            for item in pending
        ),
    )

    columns[2].metric(
        "Fraud review",
        sum(
            (item.get("decision") or {}).get("route") == "fraud_review"
            for item in pending
        ),
    )

    if not pending:
        st.info("No review items in the current session.")

    else:
        render_claim_table(pending)

        selected = st.selectbox(
            "Investigate review item",
            [result["claim_id"] for result in pending],
        )

        render_result(st.session_state.results[selected])


elif page == "System architecture":
    st.title("System architecture")

    st.graphviz_chart(
        """
        digraph VeriClaim {
            rankdir=TB;
            bgcolor="transparent";

            node [
                shape=box,
                style="rounded,filled",
                fillcolor="#172554",
                color="#38bdf8",
                fontcolor="white",
                fontname="Arial"
            ];

            edge [color="#64748b"];

            Input [label="Claim dossier"];
            Ingestion [label="Validation and ingestion"];
            Orchestrator [label="Deterministic orchestrator"];

            Form [label="Form agent"];
            Document [label="Document agent"];
            Vision [label="Vision interface"];
            Contract [label="BM25 contract retrieval"];

            Evidence [label="Evidence manager"];
            Fraud [label="Fraud-risk scorer"];
            Audit [label="Consistency auditor"];

            Store [label="Validated EvidenceStore"];
            Arbiter [label="Blind arbiter"];
            Citations [label="Citation validation"];

            Automatic [label="Automatic recommendation"];
            Review [label="Human review"];
            FraudReview [label="Fraud review"];

            Input -> Ingestion -> Orchestrator;

            Orchestrator -> Form;
            Orchestrator -> Document;
            Orchestrator -> Vision;
            Orchestrator -> Contract;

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
            Citations -> Review;
            Citations -> FraudReview;
        }
        """
    )

    st.subheader("Architectural guarantees")

    st.markdown(
        """
        - Deterministic pipeline orchestration.
        - Validated evidence interchange.
        - Evidence-only decision interface.
        - Traceable contract citations.
        - Observable extraction failures.
        - Human review for unresolved claims.
        - Explainable fraud-risk indicators.
        """
    )

    st.subheader("Current limitations")

    st.markdown(
        """
        - Synthetic SVG annotation extraction.
        - No trained raster damage model configured.
        - Heuristic, uncalibrated fraud-risk scores.
        - Local synthetic claim registry.
        - No persistent reviewer workflow.
        """
    )
