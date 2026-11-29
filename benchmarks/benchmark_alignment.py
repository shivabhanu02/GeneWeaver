
import csv
import random
import time
import statistics
from pathlib import Path

from src.alignment import smith_waterman


def generate_dna_sequence(length: int, seed: int) -> str:
    """Generate a reproducible random DNA sequence."""
    rng = random.Random(seed)
    return "".join(rng.choices("ACGT", k=length))


def benchmark_alignment(sequence_length: int, repetitions: int = 3) -> dict:
    sequence1 = generate_dna_sequence(sequence_length, 42)
    sequence2 = generate_dna_sequence(sequence_length, 43)

    execution_times = []
    alignment_score = None

    for _ in range(repetitions):
        start = time.perf_counter()
        result = smith_waterman(sequence1, sequence2)
        execution_times.append(time.perf_counter() - start)
        alignment_score = result["score"]

    return {
        "sequence_length": sequence_length,
        "repetitions": repetitions,
        "average_time_seconds": statistics.mean(execution_times),
        "minimum_time_seconds": min(execution_times),
        "maximum_time_seconds": max(execution_times),
        "alignment_score": alignment_score,
    }


def main():
    output_file = Path("benchmarks/day18_cpu_benchmark.csv")
    output_file.parent.mkdir(exist_ok=True)

    results = []

    print("\nGENEWEAVER CPU BENCHMARK")
    print("=" * 65)

    for length in [100, 250, 500]:
        result = benchmark_alignment(length)
        results.append(result)

        print(
            f"Length: {length} | "
            f"Average: {result['average_time_seconds']:.6f}s | "
            f"Score: {result['alignment_score']}"
        )

    with output_file.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to: {output_file}")


if __name__ == "__main__":
    main()
