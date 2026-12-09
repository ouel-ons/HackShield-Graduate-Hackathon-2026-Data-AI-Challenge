"""Reusable dashboard components."""

import json
from collections import Counter
from statistics import mean

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROUTE_COLORS = {
    "automatic": "#22c55e",
    "human_review": "#eab308",
    "fraud_review": "#f97316",
    "failed": "#ef4444",
}


def render_metrics(results: list[dict]) -> None:
    """Display portfolio-level indicators."""

    decisions = [item["decision"] for item in results if item.get("decision")]

    automatic = sum(decision["route"] == "automatic" for decision in decisions)

    review = sum(decision["needs_human_review"] for decision in decisions)

    latency = mean(item["total_time_ms"] for item in results) if results else 0

    columns = st.columns(4)

    columns[0].metric(
        "Processed claims",
        len(results),
    )

    columns[1].metric(
        "Automatic decisions",
        automatic,
    )

    columns[2].metric(
        "Review queue",
        review,
    )

    columns[3].metric(
        "Average latency",
        f"{latency:.2f} ms",
    )


def render_claim_table(results: list[dict]) -> None:
    """Display processed claims."""

    rows = []

    for result in results:
        decision = result.get("decision") or {}

        rows.append(
            {
                "Claim ID": result["claim_id"],
                "Decision": decision.get(
                    "coverage_decision",
                    "failed",
                ),
                "Route": decision.get(
                    "route",
                    "failed",
                ),
                "Risk": decision.get(
                    "fraud_risk",
                    "unknown",
                ),
                "Fraud score": decision.get(
                    "fraud_score",
                ),
                "Eligible EUR": decision.get(
                    "eligible_amount_eur",
                ),
                "Latency (ms)": result["total_time_ms"],
            }
        )

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True,
    )


def render_routing_chart(results: list[dict]) -> None:
    """Visualize decision routing."""

    routes = Counter(
        (item.get("decision") or {}).get(
            "route",
            "failed",
        )
        for item in results
    )

    figure = go.Figure(
        go.Pie(
            labels=list(routes),
            values=list(routes.values()),
            hole=0.65,
            marker={"colors": [ROUTE_COLORS.get(route, "#64748b") for route in routes]},
            textinfo="percent",
        )
    )

    figure.update_layout(
        title="Decision routing",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=350,
        margin={"l": 15, "r": 15, "t": 50, "b": 15},
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
    )


def render_latency_chart(results: list[dict]) -> None:
    """Visualize processing latency."""

    figure = go.Figure(
        go.Bar(
            x=[item["claim_id"] for item in results],
            y=[item["total_time_ms"] for item in results],
            marker_color="#38bdf8",
        )
    )

    figure.update_layout(
        title="Processing latency",
        yaxis_title="Milliseconds",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=350,
        margin={"l": 15, "r": 15, "t": 50, "b": 15},
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
    )


def render_fraud_gauge(decision: dict) -> None:
    """Display the heuristic fraud-risk score."""

    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=decision["fraud_score"],
            number={"valueformat": ".2f"},
            title={"text": "Fraud-risk score"},
            gauge={
                "axis": {"range": [0, 1]},
                "bar": {"color": "#38bdf8"},
                "steps": [
                    {
                        "range": [0, 0.30],
                        "color": "#14532d",
                    },
                    {
                        "range": [0.30, 0.65],
                        "color": "#854d0e",
                    },
                    {
                        "range": [0.65, 1],
                        "color": "#7f1d1d",
                    },
                ],
                "threshold": {
                    "line": {
                        "color": "#ef4444",
                        "width": 4,
                    },
                    "value": 0.65,
                },
            },
        )
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        height=280,
        margin={"l": 30, "r": 30, "t": 60, "b": 15},
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
    )

    st.caption("Heuristic risk indicator, not a probability or proof of fraud.")


def render_evidence(store: dict) -> None:
    """Display filterable evidence records."""

    evidences = store.get("evidences", [])

    st.subheader("Evidence explorer")

    sources = sorted({evidence["source_type"] for evidence in evidences})

    selected = st.multiselect(
        "Evidence sources",
        options=sources,
        default=sources,
        key=f"sources-{store['claim_id']}",
    )

    filtered = [
        evidence for evidence in evidences if evidence["source_type"] in selected
    ]

    st.caption(f"{len(filtered)} of {len(evidences)} records")

    for evidence in filtered:
        label = f"{evidence['source_type'].upper()} | {evidence['evidence_id']}"

        with st.expander(label):
            st.write(evidence["claim"])

            st.caption(f"Source: {evidence.get('source_ref', 'Unavailable')}")

            st.write(f"Extraction confidence: {evidence['confidence']:.2f}")

            st.json(
                evidence.get("attributes", {}),
                expanded=False,
            )


def render_citations(
    decision: dict,
    store: dict,
) -> None:
    """Display grounded decision citations."""

    st.subheader("Decision citations")

    records = {
        evidence["evidence_id"]: evidence for evidence in store.get("evidences", [])
    }

    for citation in decision.get("citations", []):
        evidence_id = citation["evidence_id"]

        evidence = records.get(evidence_id)

        if evidence is None:
            st.error(f"Invalid citation: {evidence_id}")
            continue

        clause = citation.get("clause_id")

        title = f"Contract clause {clause}" if clause else evidence_id

        with st.expander(title):
            st.write(citation["explanation"])
            st.caption(evidence_id)
            st.caption(evidence.get("source_ref", ""))


def render_timings(result: dict) -> None:
    """Display stage-level processing latency."""

    timings = result.get("timings_ms", {})

    figure = go.Figure(
        go.Bar(
            x=list(timings.values()),
            y=list(timings),
            orientation="h",
            marker_color="#38bdf8",
        )
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Milliseconds",
        height=400,
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
    )

    st.caption(
        "Attachment totals include specialist timings; "
        "stage durations should not all be added together."
    )


def render_result(result: dict) -> None:
    """Display an individual claim investigation."""

    st.header(result["claim_id"])

    decision = result.get("decision")
    store = result.get("evidence_store")

    if decision is None:
        st.error("No valid decision was produced.")
        st.json(result.get("issues", []))
        return

    columns = st.columns(4)

    columns[0].metric(
        "Coverage",
        decision["coverage_decision"].replace("_", " ").title(),
    )

    columns[1].metric(
        "Route",
        decision["route"].replace("_", " ").title(),
    )

    amount = decision.get("eligible_amount_eur")

    columns[2].metric(
        "Eligible amount",
        f"€{amount:,.2f}" if amount is not None else "N/A",
    )

    columns[3].metric(
        "Processing time",
        f"{result['total_time_ms']:.2f} ms",
    )

    tabs = st.tabs(
        [
            "Decision",
            "Evidence",
            "Contract citations",
            "Diagnostics",
        ]
    )

    with tabs[0]:
        left, right = st.columns([2, 1])

        with left:
            st.subheader("Decision explanation")
            st.write(decision["explanation"])

            if decision["needs_human_review"]:
                st.warning("This claim requires specialist review.")

            st.subheader("Fraud-risk indicators")

            signals = decision.get("fraud_signals", [])

            if signals:
                for signal in signals:
                    st.warning(signal)
            else:
                st.info("No configured risk indicators triggered.")

            if store:
                st.subheader("Consistency assessment")

                consistency = store["consistency"]

                st.write(f"Status: {consistency['status']}")

                for issue in consistency["issues"]:
                    st.write(f"• {issue}")

        with right:
            render_fraud_gauge(decision)

            st.metric(
                "Risk classification",
                decision["fraud_risk"].title(),
            )

    with tabs[1]:
        if store:
            render_evidence(store)

    with tabs[2]:
        if store:
            render_citations(decision, store)

    with tabs[3]:
        render_timings(result)

        st.subheader("Processing issues")

        if result.get("issues"):
            st.json(result["issues"])
        else:
            st.success("No processing issues recorded.")

        st.download_button(
            "Export complete analysis",
            data=json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
            ),
            file_name=f"{result['claim_id']}.json",
            mime="application/json",
        )
