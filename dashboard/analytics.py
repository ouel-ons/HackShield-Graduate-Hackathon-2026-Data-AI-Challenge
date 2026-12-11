"""Portfolio analytics and intelligence views."""

import json
from collections import Counter
from pathlib import Path
from statistics import mean

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.components import render_result

ROOT = Path(__file__).resolve().parents[1]

COLORS = {
    "automatic": "#3b82f6",
    "human_review": "#fbbf24",
    "fraud_review": "#f87171",
    "failed": "#64748b",
}


def label(value: str) -> str:
    return value.replace("_", " ").title()


def chart_layout(figure: go.Figure, height: int = 300) -> None:
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial", "color": "#94a3b8"},
        height=height,
        margin={"l": 15, "r": 15, "t": 20, "b": 20},
        legend={"orientation": "h", "y": -0.15},
    )


def portfolio_frame(results: list[dict]) -> pd.DataFrame:
    rows = []

    for result in results:
        decision = result.get("decision") or {}

        rows.append(
            {
                "Claim ID": result["claim_id"],
                "Coverage": label(decision.get("coverage_decision", "failed")),
                "Route": label(decision.get("route", "failed")),
                "Risk": label(decision.get("fraud_risk", "unknown")),
                "Risk score": decision.get("fraud_score"),
                "Eligible EUR": decision.get("eligible_amount_eur"),
                "Latency (ms)": result.get("total_time_ms", 0),
            }
        )

    return pd.DataFrame(rows)


def render_portfolio(results: list[dict]) -> None:
    if not results:
        st.info("Analyze the available claims to populate this workspace.")
        return

    decisions = [item["decision"] for item in results if item.get("decision")]

    routes = Counter(
        (item.get("decision") or {}).get("route", "failed") for item in results
    )

    latency = mean(item["total_time_ms"] for item in results)
    amount = sum(decision.get("eligible_amount_eur") or 0 for decision in decisions)

    columns = st.columns(4)
    columns[0].metric("Processed claims", len(results))
    columns[1].metric("Automatic routing", routes["automatic"])
    columns[2].metric(
        "Specialist reviews",
        routes["human_review"] + routes["fraud_review"],
    )
    columns[3].metric("Mean latency", f"{latency:.2f} ms")

    st.write("")

    left, right = st.columns(2)

    with left, st.container(border=True):
        st.subheader("Decision distribution")

        figure = go.Figure(
            go.Pie(
                labels=[label(route) for route in routes],
                values=list(routes.values()),
                hole=0.75,
                marker={"colors": [COLORS.get(route, "#64748b") for route in routes]},
                textinfo="percent",
            )
        )

        figure.add_annotation(
            text=f"<b>{len(results)}</b><br>Claims",
            x=0.5,
            y=0.5,
            showarrow=False,
            font={"size": 20, "color": "#f8fafc"},
        )

        chart_layout(figure)
        st.plotly_chart(figure, use_container_width=True)

    with right, st.container(border=True):
        st.subheader("Processing performance")

        figure = go.Figure(
            go.Bar(
                x=[item["claim_id"] for item in results],
                y=[item["total_time_ms"] for item in results],
                marker={
                    "color": "#3b82f6",
                    "line": {"width": 0},
                },
            )
        )

        chart_layout(figure)
        figure.update_yaxes(
            title="Milliseconds",
            gridcolor="#223149",
        )

        st.plotly_chart(figure, use_container_width=True)

    st.write("")

    left, right = st.columns(2)
    left.metric("Eligible compensation", f"€{amount:,.2f}")
    right.metric("Processing failures", routes["failed"])

    st.subheader("Claim portfolio")

    frame = portfolio_frame(results)

    search = st.text_input(
        "Search claims",
        placeholder="Enter a claim identifier...",
    )

    selected_routes = st.multiselect(
        "Filter by route",
        sorted(frame["Route"].unique()),
    )

    if search:
        frame = frame[frame["Claim ID"].str.contains(search, case=False, regex=False)]

    if selected_routes:
        frame = frame[frame["Route"].isin(selected_routes)]

    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Risk score": st.column_config.ProgressColumn(
                "Risk score",
                min_value=0,
                max_value=1,
                format="%.2f",
            ),
            "Eligible EUR": st.column_config.NumberColumn(
                "Eligible EUR",
                format="€%.2f",
            ),
            "Latency (ms)": st.column_config.NumberColumn(
                "Latency (ms)",
                format="%.2f",
            ),
        },
    )

    st.download_button(
        "Export portfolio",
        data=json.dumps(results, indent=2),
        file_name="vericlaim-portfolio.json",
        mime="application/json",
    )


def render_fraud(results: list[dict]) -> None:
    valid = [item for item in results if item.get("decision")]

    if not valid:
        st.info("Run claim analysis from the Command Center first.")
        return

    risks = Counter(item["decision"]["fraud_risk"] for item in valid)

    columns = st.columns(4)

    for column, risk in zip(columns, ["low", "medium", "high", "unknown"]):
        column.metric(f"{risk.title()} risk", risks[risk])

    st.caption(
        "Risk scores are heuristic indicators, not probabilities or proof of fraud."
    )

    ranked = sorted(
        valid,
        key=lambda item: item["decision"]["fraud_score"],
        reverse=True,
    )

    figure = go.Figure(
        go.Bar(
            x=[item["decision"]["fraud_score"] for item in ranked],
            y=[item["claim_id"] for item in ranked],
            orientation="h",
            marker_color=[
                "#f87171"
                if item["decision"]["fraud_risk"] == "high"
                else "#64748b"
                if item["decision"]["fraud_risk"] == "unknown"
                else "#3b82f6"
                for item in ranked
            ],
        )
    )

    chart_layout(figure, 320)
    figure.update_xaxes(range=[0, 1], title="Heuristic score")
    figure.update_yaxes(autorange="reversed")
    figure.add_vline(
        x=0.65,
        line_dash="dash",
        line_color="#f87171",
        annotation_text="Score threshold",
    )

    st.plotly_chart(figure, use_container_width=True)

    selected = st.selectbox(
        "Investigate risk signals",
        [item["claim_id"] for item in ranked],
    )

    result = next(item for item in ranked if item["claim_id"] == selected)

    trace = result.get("fraud_trace", [])
    store = result.get("evidence_store") or {}

    records = {item["evidence_id"]: item for item in store.get("evidences", [])}

    st.subheader("Explainable risk signals")

    if not trace:
        st.info("No structured fraud signals recorded.")

    for signal in trace:
        with st.container(border=True):
            left, right = st.columns([3, 1])

            left.markdown(f"**{label(signal['code'])}**")
            left.write(signal["description"])
            right.metric("Rule weight", f"{signal['weight']:.2f}")

            with st.expander("Supporting evidence"):
                for evidence_id in signal["evidence_ids"]:
                    evidence = records.get(evidence_id)

                    if evidence:
                        st.code(evidence_id)
                        st.write(evidence["claim"])
                        st.caption(evidence.get("source_ref", ""))
                    else:
                        st.error(f"Missing evidence: {evidence_id}")

    render_result(result)


def render_evidence_workspace(results: list[dict]) -> None:
    records = []

    for result in results:
        store = result.get("evidence_store") or {}

        for evidence in store.get("evidences", []):
            records.append(
                {
                    **evidence,
                    "claim_id": result["claim_id"],
                }
            )

    if not records:
        st.info("No evidence extracted in this session.")
        return

    counts = Counter(item["source_type"] for item in records)

    columns = st.columns(4)

    for column, source in zip(columns, ["form", "pdf", "image", "contract"]):
        column.metric(f"{source.title()} records", counts[source])

    left, right = st.columns(2)

    with left:
        claims = st.multiselect(
            "Claim identifiers",
            sorted({item["claim_id"] for item in records}),
        )

    with right:
        sources = st.multiselect(
            "Source modalities",
            sorted(counts),
        )

    query = st.text_input(
        "Search evidence",
        placeholder="Search claims, sources or evidence IDs...",
    ).casefold()

    filtered = [
        item
        for item in records
        if (not claims or item["claim_id"] in claims)
        and (not sources or item["source_type"] in sources)
        and query in json.dumps(item, ensure_ascii=False).casefold()
    ]

    st.caption(f"{len(filtered)} of {len(records)} evidence records")

    for item in filtered:
        with st.expander(
            f"{item['claim_id']} | "
            f"{item['source_type'].upper()} | "
            f"{item['evidence_id']}"
        ):
            st.write(item["claim"])
            st.caption(item.get("source_ref", ""))
            st.progress(float(item["confidence"]))
            st.caption(f"Extraction confidence: {item['confidence']:.2f}")
            st.json(item.get("attributes", {}), expanded=False)


def render_review(results: list[dict]) -> None:
    pending = [
        item
        for item in results
        if not item.get("decision") or item["decision"]["needs_human_review"]
    ]

    pending.sort(
        key=lambda item: (
            not bool(item.get("decision")),
            (item.get("decision") or {}).get("route") == "fraud_review",
            (item.get("decision") or {}).get("fraud_score", 0),
        ),
        reverse=True,
    )

    columns = st.columns(3)

    columns[0].metric("Pending cases", len(pending))
    columns[1].metric(
        "Fraud investigations",
        sum(
            (item.get("decision") or {}).get("route") == "fraud_review"
            for item in pending
        ),
    )
    columns[2].metric(
        "Processing failures",
        sum(not item.get("decision") for item in pending),
    )

    st.caption("Session-based review queue. Reviewer decisions are not persisted.")

    if not pending:
        st.info("No pending cases in the current session.")
        return

    st.dataframe(
        portfolio_frame(pending),
        hide_index=True,
        use_container_width=True,
    )

    selected = st.selectbox(
        "Open investigation",
        [item["claim_id"] for item in pending],
    )

    render_result(next(item for item in pending if item["claim_id"] == selected))


def render_performance() -> None:
    st.info(
        "Historical synthetic benchmark results. "
        "These metrics are separate from live session analytics."
    )

    reports = {
        "Official synthetic benchmark": "results/evaluation.json",
        "Additional synthetic benchmark": ("results/final/holdout-evaluation.json"),
        "Robustness scenarios": "results/perturbations.json",
        "Vision training experiment": "results/vision-training.json",
        "Vision evaluation": "results/vision-evaluation.json",
    }

    for tab, (name, filename) in zip(st.tabs(list(reports)), reports.items()):
        with tab:
            path = ROOT / filename

            if not path.is_file():
                st.warning(f"Report unavailable: {filename}")
                continue

            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                st.error(f"Unable to load report: {exc}")
                continue

            st.subheader(name)

            if isinstance(data, dict):
                metrics = data.get("metrics", data)

                if isinstance(metrics, dict):
                    numeric = [
                        (key, value)
                        for key, value in metrics.items()
                        if isinstance(value, (int, float))
                        and not isinstance(value, bool)
                    ]

                    for start in range(0, min(len(numeric), 12), 3):
                        columns = st.columns(3)

                        for column, (key, value) in zip(
                            columns, numeric[start : start + 3]
                        ):
                            column.metric(
                                label(key),
                                f"{value:.4g}",
                            )

            if "Vision" in name:
                st.warning(
                    "Experimental damage detection only. "
                    "The trained model is not used for "
                    "automatic claim decisions."
                )

            with st.expander("Complete benchmark report", expanded=True):
                st.json(data, expanded=1)

            st.download_button(
                "Download report",
                data=json.dumps(data, indent=2),
                file_name=path.name,
                mime="application/json",
                key=f"download-{filename}",
            )
