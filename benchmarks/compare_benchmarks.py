
import csv
from pathlib import Path
from datetime import date

BASE = Path("benchmarks")

CPU_FILE = BASE / "day18_cpu_benchmark.csv"
GPU_FILE = BASE / "day11_gpu_benchmark.csv"
REPORT_FILE = BASE / "day19_benchmark_report.md"


def read_csv(path):
    with path.open("r", newline="") as file:
        return list(csv.DictReader(file))


def main():
    if not CPU_FILE.exists() or not GPU_FILE.exists():
        raise FileNotFoundError("A benchmark CSV file is missing.")

    laptop_cpu = read_csv(CPU_FILE)
    t4_results = read_csv(GPU_FILE)

    lines = [
        "# GeneWeaver Benchmark Report",
        "",
        f"Report generated: {date.today()}",
        "",
        "## 1. Laptop CPU benchmark",
        "",
        "Hardware: HP laptop CPU (Intel i5-1235U).",
        "",
        "| Sequence length | Average time (ms) | Alignment score |",
        "|---:|---:|---:|",
    ]

    for row in laptop_cpu:
        lines.append(
            f"| {row['sequence_length']} "
            f"| {float(row['average_time_seconds']) * 1000:.3f} "
            f"| {row['alignment_score']} |"
        )

    lines.extend([
        "",
        "## 2. Paired CPU/GPU benchmark",
        "",
        "Hardware: NVIDIA Tesla T4 (Day 11 benchmark).",
        "",
        "| Length (bp) | Batch | CPU (ms) | GPU (ms) | Speedup | Correctness |",
        "|---:|---:|---:|---:|---:|---|",
    ])

    for row in t4_results:
        lines.append(
            f"| {row['sequence_length']} "
            f"| {row['batch_size']} "
            f"| {float(row['cpu_average_ms']):.3f} "
            f"| {float(row['gpu_average_ms']):.3f} "
            f"| {float(row['speedup']):.2f}x "
            f"| {row['correctness']} |"
        )

    lines.extend([
        "",
        "## 3. Findings",
        "",
        "- The laptop CPU measurements are from Day 18.",
        "- The paired CPU/GPU measurements are from Day 11 on Tesla T4.",
        "- The Day 11 results report matching CPU/GPU alignment scores.",
        "- The highest previously measured Tesla T4 speedup was "
        f"{max(float(row['speedup']) for row in t4_results):.2f}x.",
        "- Laptop CPU results must not be directly compared with Tesla T4 "
        "GPU results because the hardware and benchmark configurations differ.",
        "",
        "## 4. Limitations",
        "",
        "- No new GPU measurements were collected for this report.",
        "- GPU performance depends on workload size, hardware and transfer overhead.",
        "- Historical measurements are retained without modification.",
        "",
    ])

    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")

    print("GeneWeaver benchmark report generated.")
    print(f"Report: {REPORT_FILE}")
    print(f"Laptop CPU measurements: {len(laptop_cpu)}")
    print(f"Tesla T4 configurations: {len(t4_results)}")


if __name__ == "__main__":
    main()
