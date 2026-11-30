# GeneWeaver Benchmark Report

Report generated: 2026-11-30

## 1. Laptop CPU benchmark

Hardware: HP laptop CPU (Intel i5-1235U).

| Sequence length | Average time (ms) | Alignment score |
|---:|---:|---:|
| 100 | 2.878 | 43 |
| 250 | 17.064 | 105 |
| 500 | 150.122 | 210 |

## 2. Paired CPU/GPU benchmark

Hardware: NVIDIA Tesla T4 (Day 11 benchmark).

| Length (bp) | Batch | CPU (ms) | GPU (ms) | Speedup | Correctness |
|---:|---:|---:|---:|---:|---|
| 128 | 32 | 197.851 | 7.021 | 28.18x | PASS |
| 128 | 128 | 532.048 | 6.936 | 76.70x | PASS |
| 128 | 256 | 1048.935 | 7.825 | 134.05x | PASS |
| 256 | 32 | 1042.473 | 31.946 | 32.63x | PASS |
| 256 | 128 | 2041.783 | 31.042 | 65.77x | PASS |
| 256 | 256 | 4566.959 | 32.274 | 141.50x | PASS |

## 3. Findings

- The laptop CPU measurements are from Day 18.
- The paired CPU/GPU measurements are from Day 11 on Tesla T4.
- The Day 11 results report matching CPU/GPU alignment scores.
- The highest previously measured Tesla T4 speedup was 141.50x.
- Laptop CPU results must not be directly compared with Tesla T4 GPU results because the hardware and benchmark configurations differ.

## 4. Limitations

- No new GPU measurements were collected for this report.
- GPU performance depends on workload size, hardware and transfer overhead.
- Historical measurements are retained without modification.
