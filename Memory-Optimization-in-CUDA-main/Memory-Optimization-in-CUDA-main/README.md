# Experiment 6: Memory Optimization in CUDA

**Coalesced vs. Uncoalesced Global Memory Access, Naive Matrix Multiplication, and GPU Execution-Time Comparison**

---

## 1. Aim

To study how the global-memory access pattern of a CUDA kernel affects GPU performance by:
1. Comparing an **uncoalesced** (`transposeNaive`) and a **coalesced shared-memory** (`transposeCoalesced`) matrix transpose.
2. Benchmarking a **naive matrix multiplication** (`matMulNaive`) kernel to observe memory-bound behavior.
3. Measuring GPU execution times accurately with **CUDA Events**, computing **Effective Bandwidth (GB/s)** and **GFLOPS**, and verifying all GPU outputs against CPU references.

---

## 2. Hardware & Software Environment

| Component | Details |
| :--- | :--- |
| **GPU** | NVIDIA GeForce RTX 4050 Laptop GPU |
| **Compute Capability** | `8.9` (Ada Lovelace) |
| **VRAM** | `6141 MiB` GDDR6 |
| **CUDA Compiler** | `nvcc` 12.4 (`V12.4.131`), compiled with `-O2 -arch=sm_89` |
| **Driver Version** | `591.74` |

---

## 3. Theory & Key Concepts

### 3.1 Memory Coalescing
GPU threads execute in groups of 32 called **warps**. When all 32 threads in a warp access contiguous (neighboring) addresses in global memory, the memory controller merges them into **1–4 wide memory transactions** (*coalesced*). When threads access strided addresses (`base + i * N`), the warp requires **up to 32 separate transactions**, wasting most fetched cache-line bytes and severely reducing effective bandwidth.

### 3.2 Matrix Transpose (`out[j][i] = in[i][j]`)
- **Uncoalesced Kernel (`transposeNaive`):** Consecutive threads read consecutive elements of a row (coalesced), but write to elements `N` apart in a column (**strided / uncoalesced**).
- **Coalesced Kernel (`transposeCoalesced`):** Each `32 × 32` thread block loads a tile into fast on-chip `__shared__ float tile[32][33]` with coalesced reads, synchronizes with `__syncthreads()`, swaps block coordinates, and writes the transposed tile back to global memory with **coalesced writes**. The `+1` column padding eliminates **shared-memory bank conflicts**.

### 3.3 Naive Matrix Multiplication (`C = A × B`)
Each thread computes one element `C[row][col]` in `N` iterations, performing **2 global memory reads and 1 multiply-add (2 FLOPs)** per iteration. Because no data is reused via shared memory, the kernel issues $2N^3$ global loads for $2N^3$ FLOPs (~1 global load per FLOP) and remains heavily **memory-bound**.

---

## 4. Observation Table (Default Lab Sizes: `NT = 4096`, `NM = 1024`)

Following Step 7 of the lab manual, the program was executed **3 consecutive times** (warmed-up Run 3 values reported below; full logs in [results/raw-output.txt](results/raw-output.txt) and [results/results.csv](results/results.csv)):

| Kernel | Matrix Size `N` | Time (ms) | Speedup | Bandwidth (GB/s) / GFLOPS | Result |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Transpose: Uncoalesced** | `4096` | `1.902 ms` | `1.00x` (baseline) | `70.6 GB/s` | **PASS** |
| **Transpose: Coalesced** | `4096` | `0.890 ms` | **`2.14x`** | `150.8 GB/s` | **PASS** |
| **Naive Matrix Multiplication** | `1024` | `3.181 ms` | — | `675.2 GFLOPS` | **PASS** |

- **Speedup of coalesced over uncoalesced transpose (`N = 4096`):** **`2.14x`**
- **GPU model used:** `NVIDIA GeForce RTX 4050 Laptop GPU` | **Compute capability:** `8.9`

### Summary Graph (Default Sizes)
![Experiment 6 Summary Comparison](graphs/04_summary_comparison.png)

---

## 5. Scaling Sweep Results & Graphs

To further analyze memory hierarchy effects (L2 cache vs. GDDR6 DRAM), the kernels were benchmarked across four matrix sizes:

### 5.1 Matrix Transpose Scaling (`N = 1024` to `8192`)

| Matrix Size `N` | Uncoalesced (ms) | Uncoalesced (GB/s) | Coalesced (ms) | Coalesced (GB/s) | Speedup | Verification |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1024` | `0.119` | `70.7` | `0.025` | `335.1` | **`4.74x`** | PASS |
| `2048` | `0.479` | `70.0` | `0.217` | `154.3` | **`2.20x`** | PASS |
| `4096` | `1.902` | `70.6` | `0.890` | `150.8` | **`2.14x`** | PASS |
| `8192` | `7.330` | `73.2` | `3.813` | `140.8` | **`1.92x`** | PASS |

![Matrix Transpose Execution Time](graphs/01_transpose_execution_time.png)
![Matrix Transpose Bandwidth and Speedup](graphs/02_transpose_bandwidth_speedup.png)

### 5.2 Naive Matrix Multiplication Scaling (`N = 256` to `2048`)

| Matrix Size `N` | Execution Time (ms) | Throughput (GFLOPS) | Verification |
| :---: | :---: | :---: | :---: |
| `256` | `0.056` | `595.8` | PASS |
| `512` | `0.408` | `658.0` | PASS |
| `1024` | `3.190` | `673.2` | PASS |
| `2048` | `22.479` | `764.3` | PASS |

![Naive Matrix Multiplication Scaling](graphs/03_matmul_scaling.png)

---

## 6. Analysis & Key Observations

1. **Coalesced Transpose Achieves >2x Speedup:** At `N = 4096`, moving the strided transposition into on-chip shared memory increased effective bandwidth from `70.6 GB/s` to `150.8 GB/s` (~78.5% of the RTX 4050's theoretical GDDR6 peak), cutting runtime from `1.902 ms` to `0.890 ms` (**`2.14x` speedup**).
2. **L2 Cache Effect at `N = 1024`:** At `N = 1024`, both matrices occupy only `8 MB` total (`2 × 4 MB`), which fits inside the RTX 4050's large Ada Lovelace L2 cache — producing `335.1 GB/s` effective bandwidth and a **`4.74x`** speedup.
3. **Naive MatMul is Heavily Memory-Bound:** Even at `N = 2048`, `matMulNaive` reaches only `764.3 GFLOPS` — a small fraction of the RTX 4050's peak FP32 compute (~9,000 GFLOPS). Execution time scales cubically ($O(N^3)$: `0.408 ms → 3.190 ms → 22.479 ms`, roughly `~7.8x` per `2x` increase in `N`), confirming the need for shared-memory tiling.
4. **Macro Shadowing Note:** In the lab manual's `CHECK(call)` macro, renaming the internal variable from `cudaError_t e` to `cudaError_t _err` prevents name shadowing with `cudaEvent_t e` in `timeTranspose()` and `main()`.

---

## 7. Viva Questions & Answers

1. **What is a warp, and what does it mean for a memory access to be coalesced?**
   A warp is a group of 32 threads executed in lockstep (SIMT) on an SM. A memory access is coalesced when all 32 threads in a warp access contiguous memory addresses, allowing the hardware to combine them into the minimum number of wide memory transactions.
2. **Which access in the uncoalesced transpose is strided: the read or the write? Why?**
   The **write** (`out[x * N + y]`) is strided by `N` elements because `threadIdx.x` varies fastest within a warp and multiplies `N`. The read (`in[y * N + x]`) is coalesced because consecutive threads access consecutive `x` indices.
3. **Why is `__syncthreads()` required in the coalesced transpose?**
   It ensures all threads in the block have finished writing their elements into `tile[][]` before any thread begins reading transposed elements from `tile[][]`, preventing race conditions.
4. **What is a shared-memory bank conflict, and what does the `+1` padding do?**
   Shared memory is divided into 32 banks. When multiple threads in a warp access different addresses in the *same* bank (e.g., reading a column of a `32 × 32` array), accesses serialize. Padding to `tile[32][33]` shifts each row by 1 bank so column accesses spread across all 32 banks conflict-free.
5. **Why do we use CUDA events instead of a CPU timer around the kernel launch?**
   Kernel launches are asynchronous — a CPU timer only measures launch overhead unless explicitly synchronized. CUDA events are recorded directly in the GPU stream and measure true device execution time with microsecond precision.
6. **How many global-memory reads does one thread perform in naive matmul for `N = 1024`?**
   Each iteration reads `A[row*N + k]` and `B[k*N + col]` (2 reads), so `2 × 1024 = 2048` global-memory reads per thread.
7. **How would shared-memory tiling reduce the global traffic of matrix multiplication?**
   By loading `TILE × TILE` sub-matrices of `A` and `B` into shared memory once and reusing each loaded element `TILE` times across the block, global-memory traffic is reduced by a factor of `TILE` (e.g., `16x` or `32x`).

---

## 8. Repository Structure & Reproduction

```text
cuda-memory-optimization/
├── README.md                          # Complete report, results, graphs & viva answers
├── src/
│   └── exp6.cu                        # CUDA C/C++ source code (all 3 kernels + verification)
├── results/
│   ├── raw-output.txt                 # Exact nvcc & GPU benchmark output
│   └── results.csv                    # Structured tabular results
├── graphs/
│   ├── 01_transpose_execution_time.png
│   ├── 02_transpose_bandwidth_speedup.png
│   ├── 03_matmul_scaling.png
│   └── 04_summary_comparison.png
└── scripts/
    └── generate_graphs.py             # Matplotlib script to regenerate all graphs
```

### Compile & Run
```bash
# Compile
nvcc -O2 -arch=sm_89 -o exp6 src/exp6.cu

# Run default sizes (NT=4096, NM=1024)
./exp6

# Regenerate graphs
python scripts/generate_graphs.py
```
