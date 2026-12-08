
import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src.pipeline import run_pipeline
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


# --------------------------------------------------
# Run DNA Analysis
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

            st.session_state.geneweaver_result = result

            st.success(
                "DNA analysis completed successfully!"
            )

        except Exception as error:
            st.session_state.geneweaver_result = None

            st.error(
                f"Analysis failed: {type(error).__name__}: {error}"
            )


# --------------------------------------------------
# Display Analysis Results
# --------------------------------------------------

result = st.session_state.geneweaver_result

if result is not None:

    summary = result["summary"]

    st.success("DNA analysis results are available.")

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

    st.subheader("Execution Summary")

    st.write(
        "Execution backends:",
        ", ".join(summary["alignment_backends"]) or "None",
    )

    # --------------------------------------------------
    # Display Individual Records
    # --------------------------------------------------

    for record in result["records"]:

        st.divider()

        st.subheader(
            f"Record: {record['record_id']}"
        )

        st.write(
            "Description:",
            record["description"],
        )

        st.write(
            "Sequence length:",
            record["sequence_length"],
        )

        st.write(
            "Backend:",
            record["alignment_backend"],
        )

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

    # --------------------------------------------------
    # Day 24 - Downloadable Analysis Reports
    # --------------------------------------------------

    st.divider()

    st.header("📥 Download Analysis Reports")

    st.write(
        "Download your actual GeneWeaver analysis results "
        "in PDF, JSON, and CSV formats."
    )

    # Complete JSON Report

    report_json = json.dumps(
        result,
        indent=4,
        default=str,
    )

    st.download_button(
        label="📄 Download Complete Analysis Report (JSON)",
        data=report_json,
        file_name="geneweaver_analysis_report.json",
        mime="application/json",
        key="download_json_report",
        on_click="ignore",
    )

    # Collect Alignment and Guide RNA Results

    alignment_export = []
    guide_export = []

    for export_record in result["records"]:

        record_id = export_record["record_id"]

        for alignment in export_record["alignments"]:

            alignment_export.append({
                "record_id": record_id,
                "chunk_id": alignment["chunk_id"],
                "start": alignment["start"],
                "end": alignment["end"],
                "score": alignment["alignment"]["score"],
                "aligned_sequence1": alignment["alignment"]["aligned_sequence1"],
                "aligned_sequence2": alignment["alignment"]["aligned_sequence2"],
            })

        for match in export_record["guide_matches"]:

            guide_export.append({
                "record_id": record_id,
                **match,
            })

    # Alignment CSV

    alignment_df = pd.DataFrame(
        alignment_export,
        columns=[
            "record_id",
            "chunk_id",
            "start",
            "end",
            "score",
            "aligned_sequence1",
            "aligned_sequence2",
        ],
    )

    st.download_button(
        label="📊 Download Alignment Results (CSV)",
        data=alignment_df.to_csv(index=False),
        file_name="geneweaver_alignment_results.csv",
        mime="text/csv",
        key="download_alignment_csv",
        on_click="ignore",
    )

    # Guide RNA CSV

    guide_df = pd.DataFrame(guide_export)

    if not guide_df.empty:

        st.download_button(
            label="🧬 Download Guide RNA Matches (CSV)",
            data=guide_df.to_csv(index=False),
            file_name="geneweaver_guide_rna_matches.csv",
            mime="text/csv",
            key="download_guide_csv",
            on_click="ignore",
        )

    else:
        st.info(
            "No guide RNA matches available to download."
        )

    # --------------------------------------------------
    # PDF Analysis Report
    # --------------------------------------------------

    st.subheader("📕 PDF Analysis Report")

    try:

        pdf_data = create_pdf_report(result)

        st.download_button(
            label="📥 Download Complete Analysis Report (PDF)",
            data=pdf_data,
            file_name="geneweaver_analysis_report.pdf",
            mime="application/pdf",
            key="download_pdf_report",
            on_click="ignore",
        )

    except Exception as error:

        st.error(
            f"PDF generation failed: {type(error).__name__}: {error}"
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

    st.subheader("NVIDIA Tesla T4 Performance")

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

    st.subheader("CPU Benchmark Analysis")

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

    st.subheader("Historical GPU Benchmark Analysis")

    valid_gpu = gpu_df.dropna(
        subset=["speedup", "correctness"]
    ).copy()

    if not valid_gpu.empty:

        average_speedup = (
            valid_gpu["speedup"].mean()
        )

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
