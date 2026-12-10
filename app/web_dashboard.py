
import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src.pipeline import run_pipeline
from src.history import (
    initialize_database,
    save_analysis,
    get_all_history,
    get_analysis_by_id,
    delete_analysis,
)
from app.pdf_report import create_pdf_report


# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="GeneWeaver",
    page_icon="🧬",
    layout="wide",
)


# --------------------------------------------------
# Initialize Analysis History Database
# --------------------------------------------------

initialize_database()


# --------------------------------------------------
# Helper Functions
# --------------------------------------------------

def create_csv_exports(result):
    alignment_export = []
    guide_export = []

    for record in result["records"]:
        record_id = record["record_id"]

        for alignment in record["alignments"]:
            alignment_export.append({
                "record_id": record_id,
                "chunk_id": alignment["chunk_id"],
                "start": alignment["start"],
                "end": alignment["end"],
                "score": alignment["alignment"]["score"],
                "aligned_sequence1": alignment["alignment"]["aligned_sequence1"],
                "aligned_sequence2": alignment["alignment"]["aligned_sequence2"],
            })

        for match in record["guide_matches"]:
            guide_export.append({
                "record_id": record_id,
                **match,
            })

    alignment_columns = [
        "record_id",
        "chunk_id",
        "start",
        "end",
        "score",
        "aligned_sequence1",
        "aligned_sequence2",
    ]

    alignment_df = pd.DataFrame(
        alignment_export,
        columns=alignment_columns,
    )

    guide_df = pd.DataFrame(guide_export)

    return alignment_df, guide_df


def display_result_summary(result):
    summary = result["summary"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Records Processed",
        summary["records_processed"],
    )

    col2.metric(
        "Chunks Aligned",
        summary["chunks_aligned"],
    )

    col3.metric(
        "Guide RNA Matches",
        summary["guide_matches_found"],
    )

    st.write(
        "Execution backends:",
        ", ".join(summary["alignment_backends"]) or "None",
    )


def display_record_details(result):
    for record in result["records"]:
        st.divider()

        st.subheader(f"Record: {record['record_id']}")

        st.write("Description:", record["description"])
        st.write("Sequence length:", record["sequence_length"])
        st.write("Backend:", record["alignment_backend"])

        st.markdown("#### Alignment Results")

        alignment_rows = []

        for item in record["alignments"]:
            alignment_rows.append({
                "Chunk": item["chunk_id"],
                "Start": item["start"],
                "End": item["end"],
                "Score": item["alignment"]["score"],
                "Aligned DNA": item["alignment"]["aligned_sequence1"],
                "Aligned Target": item["alignment"]["aligned_sequence2"],
            })

        st.dataframe(
            alignment_rows,
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### Guide RNA Matches")

        if record["guide_matches"]:
            st.dataframe(
                record["guide_matches"],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No guide RNA matches found.")


def display_download_buttons(result, prefix):
    alignment_df, guide_df = create_csv_exports(result)

    st.download_button(
        label="📄 Download JSON Report",
        data=json.dumps(result, indent=4, default=str),
        file_name=f"{prefix}_analysis_report.json",
        mime="application/json",
        key=f"{prefix}_json",
        on_click="ignore",
    )

    st.download_button(
        label="📊 Download Alignment CSV",
        data=alignment_df.to_csv(index=False),
        file_name=f"{prefix}_alignment_results.csv",
        mime="text/csv",
        key=f"{prefix}_alignment_csv",
        on_click="ignore",
    )

    if not guide_df.empty:
        st.download_button(
            label="🧬 Download Guide RNA CSV",
            data=guide_df.to_csv(index=False),
            file_name=f"{prefix}_guide_rna_matches.csv",
            mime="text/csv",
            key=f"{prefix}_guide_csv",
            on_click="ignore",
        )

    try:
        pdf_data = create_pdf_report(result)

        st.download_button(
            label="📕 Download PDF Report",
            data=pdf_data,
            file_name=f"{prefix}_analysis_report.pdf",
            mime="application/pdf",
            key=f"{prefix}_pdf",
            on_click="ignore",
        )

    except Exception as error:
        st.error(
            f"PDF generation failed: {type(error).__name__}: {error}"
        )


def normalize_backends(item):
    raw_backends = item.get("execution_backends") or "[]"

    if isinstance(raw_backends, str):
        try:
            return json.loads(raw_backends)
        except (json.JSONDecodeError, TypeError):
            return []

    if isinstance(raw_backends, list):
        return raw_backends

    return []


def sort_history(records, sort_choice):
    if sort_choice == "Newest first":
        return sorted(
            records,
            key=lambda item: item["id"],
            reverse=True,
        )

    if sort_choice == "Oldest first":
        return sorted(
            records,
            key=lambda item: item["id"],
        )

    if sort_choice == "Most chunks":
        return sorted(
            records,
            key=lambda item: item["chunks_aligned"],
            reverse=True,
        )

    if sort_choice == "Most guide RNA matches":
        return sorted(
            records,
            key=lambda item: item["guide_matches_found"],
            reverse=True,
        )

    if sort_choice == "Highest analysis ID":
        return sorted(
            records,
            key=lambda item: item["id"],
            reverse=True,
        )

    return records


# --------------------------------------------------
# Application Header
# --------------------------------------------------

st.title("🧬 GeneWeaver")
st.subheader("GPU-Accelerated CRISPR Alignment Engine")

st.write(
    "Analyze DNA sequences using FASTA parsing, "
    "Smith-Waterman alignment, and guide RNA matching."
)


# --------------------------------------------------
# Sidebar Configuration
# --------------------------------------------------

st.sidebar.header("Analysis Configuration")

uploaded_file = st.sidebar.file_uploader(
    "Upload FASTA file",
    type=["fasta", "fa", "fna"],
)

target_sequence = st.sidebar.text_input(
    "Target DNA sequence",
    value="ACGTACGT",
)

chunk_size = st.sidebar.number_input(
    "Chunk size",
    min_value=1,
    value=8,
    step=1,
)

guide_rna = st.sidebar.text_input(
    "Guide RNA (optional)",
    value="ACGU",
)

backend = st.sidebar.selectbox(
    "Execution backend",
    ["auto", "cpu", "gpu"],
    index=1,
)


# --------------------------------------------------
# Session State
# --------------------------------------------------

if "geneweaver_result" not in st.session_state:
    st.session_state.geneweaver_result = None

if "geneweaver_saved_id" not in st.session_state:
    st.session_state.geneweaver_saved_id = None


# --------------------------------------------------
# Run DNA Analysis and Save to History
# --------------------------------------------------

if st.sidebar.button("Run DNA Analysis", type="primary"):

    if uploaded_file is None:
        st.error("Please upload a FASTA file.")

    elif not target_sequence.strip():
        st.error("Please enter a target DNA sequence.")

    else:
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                fasta_path = Path(temp_dir) / uploaded_file.name

                fasta_path.write_bytes(
                    uploaded_file.getvalue()
                )

                with st.spinner("Running GeneWeaver analysis..."):
                    result = run_pipeline(
                        fasta_path=fasta_path,
                        target_sequence=target_sequence,
                        chunk_size=int(chunk_size),
                        guide_rna=guide_rna.strip() or None,
                        execution_backend=backend,
                    )

            history_id = save_analysis(result)

            st.session_state.geneweaver_result = result
            st.session_state.geneweaver_saved_id = history_id

            st.success(
                f"Analysis completed and saved to history. "
                f"History ID: {history_id}"
            )

        except Exception as error:
            st.session_state.geneweaver_result = None
            st.session_state.geneweaver_saved_id = None

            st.error(
                f"Analysis failed: {type(error).__name__}: {error}"
            )


# --------------------------------------------------
# Display Current Analysis Results
# --------------------------------------------------

result = st.session_state.geneweaver_result

if result is not None:
    st.divider()
    st.header("🧬 Current DNA Analysis Results")

    display_result_summary(result)
    display_record_details(result)

    st.divider()
    st.header("📥 Download Current Analysis Reports")

    display_download_buttons(
        result,
        f"geneweaver_current_{st.session_state.geneweaver_saved_id}",
    )


# --------------------------------------------------
# Day 26 - Search, Filter and Sort Analysis History
# --------------------------------------------------

st.divider()
st.header("🗂️ Analysis History")

st.write(
    "Search, filter, sort, view, download, or delete previously completed "
    "DNA analyses stored in the local GeneWeaver SQLite database."
)

history_records = get_all_history()

if history_records:

    st.success(
        f"{len(history_records)} saved analysis record(s) found."
    )

    # Normalize backend values.
    for item in history_records:
        item["backend_list"] = normalize_backends(item)

    # Search and backend filter.
    filter_col1, filter_col2 = st.columns([2, 1])

    with filter_col1:
        history_search = st.text_input(
            "🔎 Search by analysis ID or date",
            placeholder="Example: 12 or 2026-12-09",
            key="history_search_query",
        )

    all_backends = sorted({
        str(backend_name).lower()
        for item in history_records
        for backend_name in item["backend_list"]
        if backend_name
    })

    with filter_col2:
        selected_backends = st.multiselect(
            "Filter by execution backend",
            options=all_backends,
            default=all_backends,
            key="history_backend_filter",
        )

    # Sorting options.
    sort_choice = st.selectbox(
        "Sort history by",
        options=[
            "Newest first",
            "Oldest first",
            "Most chunks",
            "Most guide RNA matches",
            "Highest analysis ID",
        ],
        index=0,
        key="history_sort_choice",
    )

    # Apply search and backend filters.
    filtered_history = []
    search_term = history_search.strip().lower()

    for item in history_records:

        item_backends = [
            str(backend_name).lower()
            for backend_name in item["backend_list"]
        ]

        matches_search = (
            not search_term
            or search_term in str(item["id"]).lower()
            or search_term in str(item["analysis_date"]).lower()
        )

        matches_backend = (
            not selected_backends
            or any(
                backend_name in selected_backends
                for backend_name in item_backends
            )
        )

        if matches_search and matches_backend:
            filtered_history.append(item)

    # Apply sorting.
    filtered_history = sort_history(
        filtered_history,
        sort_choice,
    )

    st.caption(
        f"Showing {len(filtered_history)} of "
        f"{len(history_records)} saved analyses."
    )

    if filtered_history:

        # History table.
        history_table = []

        for item in filtered_history:
            history_table.append({
                "History ID": item["id"],
                "Analysis Date": item["analysis_date"],
                "Records": item["records_processed"],
                "Chunks": item["chunks_aligned"],
                "Guide Matches": item["guide_matches_found"],
                "Backends": ", ".join(item["backend_list"]) or "None",
            })

        st.dataframe(
            pd.DataFrame(history_table),
            use_container_width=True,
            hide_index=True,
        )

        # Select a filtered analysis.
        history_ids = [
            item["id"]
            for item in filtered_history
        ]

        selected_id = st.selectbox(
            "Select a filtered analysis to view or download",
            options=history_ids,
            format_func=lambda history_id: (
                f"Analysis #{history_id} - "
                + next(
                    (
                        item["analysis_date"]
                        for item in filtered_history
                        if item["id"] == history_id
                    ),
                    "Unknown date",
                )
            ),
            key="selected_history_id",
        )

        selected_analysis = get_analysis_by_id(selected_id)

        if selected_analysis:

            historical_result = selected_analysis["result"]

            st.subheader(
                f"📋 Saved Analysis #{selected_id}"
            )

            st.write(
                "Analysis date:",
                selected_analysis["analysis_date"],
            )

            display_result_summary(historical_result)

            with st.expander(
                "View saved DNA alignment details",
                expanded=False,
            ):
                display_record_details(historical_result)

            # Historical downloads.
            st.subheader("Download Previous Analysis Reports")

            display_download_buttons(
                historical_result,
                f"geneweaver_history_{selected_id}",
            )

            st.divider()
            st.subheader("Delete Saved Analysis")

            st.warning(
                "Deleting an analysis permanently removes that history "
                "entry from the local database."
            )

            confirm_delete = st.checkbox(
                f"Confirm deletion of Analysis #{selected_id}",
                key=f"confirm_delete_{selected_id}",
            )

            if st.button(
                "🗑️ Delete Selected Analysis",
                disabled=not confirm_delete,
                key=f"delete_history_{selected_id}",
            ):

                if delete_analysis(selected_id):

                    st.success(
                        f"Analysis #{selected_id} deleted successfully."
                    )

                    if st.session_state.geneweaver_saved_id == selected_id:
                        st.session_state.geneweaver_result = None
                        st.session_state.geneweaver_saved_id = None

                    st.rerun()

                else:
                    st.error(
                        "The selected analysis could not be deleted."
                    )

        else:
            st.warning(
                "The selected analysis could not be loaded."
            )

    else:
        st.info(
            "No analyses match the current search and backend filters. "
            "Change or clear the filters to see saved analyses."
        )

else:
    st.info(
        "No analysis history is available yet. "
        "Run your first DNA analysis to create a history record."
    )


# --------------------------------------------------
# Benchmark Results Dashboard
# --------------------------------------------------

st.divider()
st.header("📊 Performance Benchmark Results")

benchmark_report = Path(
    "benchmarks/day19_benchmark_report.md"
)

if benchmark_report.exists():

    with st.expander(
        "View CPU and GPU Benchmark Report",
        expanded=True,
    ):

        report_content = benchmark_report.read_text(
            encoding="utf-8"
        )

        st.markdown(report_content)

else:
    st.warning(
        "Benchmark report not found. "
        "Run the benchmark comparison script first."
    )


# --------------------------------------------------
# Interactive Benchmark Charts
# --------------------------------------------------

st.divider()
st.header("📈 Interactive Performance Charts")

cpu_csv = Path(
    "benchmarks/day18_cpu_benchmark.csv"
)

gpu_csv = Path(
    "benchmarks/day11_gpu_benchmark.csv"
)

cpu_df = pd.DataFrame()
gpu_df = pd.DataFrame()


# CPU Performance Chart

if cpu_csv.exists():

    cpu_df = pd.read_csv(cpu_csv)

    cpu_df["average_time_ms"] = (
        cpu_df["average_time_seconds"] * 1000
    )

    st.subheader("Laptop CPU Performance")

    st.caption(
        "Hardware: Intel Core i5-1235U"
    )

    cpu_chart = cpu_df[
        ["sequence_length", "average_time_ms"]
    ].set_index("sequence_length")

    st.bar_chart(cpu_chart)

else:
    st.warning(
        "CPU benchmark CSV not found."
    )


# GPU Performance Chart

if gpu_csv.exists():

    gpu_df = pd.read_csv(gpu_csv)

    gpu_df["configuration"] = (
        gpu_df["sequence_length"].astype(str)
        + " bp / "
        + gpu_df["batch_size"].astype(str)
        + " candidates"
    )

    st.subheader(
        "NVIDIA Tesla T4 Performance"
    )

    st.caption(
        "Historical GPU benchmark results from Day 11."
    )

    gpu_chart = gpu_df[
        ["configuration", "gpu_average_ms"]
    ].set_index("configuration")

    st.bar_chart(gpu_chart)

else:
    st.warning(
        "GPU benchmark CSV not found."
    )


st.info(
    "CPU and GPU charts show measurements from different "
    "benchmark sessions. They should not be interpreted as "
    "a direct performance comparison."
)


# --------------------------------------------------
# Day 22 - Benchmark Insights
# --------------------------------------------------

st.divider()
st.header("🔍 Benchmark Insights")


# CPU Benchmark Insights

if not cpu_df.empty:

    st.subheader(
        "CPU Benchmark Analysis"
    )

    fastest_cpu = cpu_df.loc[
        cpu_df["average_time_seconds"].idxmin()
    ]

    slowest_cpu = cpu_df.loc[
        cpu_df["average_time_seconds"].idxmax()
    ]

    average_cpu_ms = (
        cpu_df["average_time_seconds"].mean() * 1000
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average CPU Time",
        f"{average_cpu_ms:.3f} ms",
    )

    col2.metric(
        "Fastest Test",
        f'{int(fastest_cpu["sequence_length"])} bp',
        f'{fastest_cpu["average_time_seconds"] * 1000:.3f} ms',
    )

    col3.metric(
        "Slowest Test",
        f'{int(slowest_cpu["sequence_length"])} bp',
        f'{slowest_cpu["average_time_seconds"] * 1000:.3f} ms',
    )

    st.caption(
        "CPU insights are calculated from the recorded "
        "laptop benchmark measurements."
    )


# Historical GPU Benchmark Insights

if not gpu_df.empty:

    st.subheader(
        "Historical GPU Benchmark Analysis"
    )

    valid_gpu = gpu_df.dropna(
        subset=["speedup", "correctness"]
    ).copy()

    if not valid_gpu.empty:

        average_speedup = valid_gpu["speedup"].mean()

        best_gpu = valid_gpu.loc[
            valid_gpu["speedup"].idxmax()
        ]

        passed_tests = (
            valid_gpu["correctness"]
            .astype(str)
            .str.upper()
            .eq("PASS")
            .sum()
        )

        total_tests = len(valid_gpu)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Average Recorded Speedup",
            f"{average_speedup:.2f}x",
        )

        col2.metric(
            "Highest Recorded Speedup",
            f'{best_gpu["speedup"]:.2f}x',
        )

        col3.metric(
            "Correctness Passed",
            f"{passed_tests}/{total_tests}",
        )

        st.caption(
            "Historical NVIDIA Tesla T4 benchmark results "
            "from Day 11. These are not new GPU measurements."
        )

    else:
        st.warning(
            "No valid GPU benchmark records found."
        )


st.info(
    "Insights are calculated from the saved benchmark CSV files. "
    "Historical GPU results and laptop CPU results come from "
    "different hardware and sessions, so their timings are "
    "not a direct comparison."
)
