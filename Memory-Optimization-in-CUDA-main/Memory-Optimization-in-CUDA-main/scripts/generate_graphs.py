import os
import matplotlib.pyplot as plt
import numpy as np

os.makedirs("graphs", exist_ok=True)

# Set clean, modern styling
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#f8f9fa",
    "axes.grid": True,
    "grid.alpha": 0.35,
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
})

# Real measured data on NVIDIA GeForce RTX 4050 Laptop GPU (sm_89)
transpose_N = [1024, 2048, 4096, 8192]
t_uncoalesced = [0.119, 0.479, 1.902, 7.330]
t_coalesced   = [0.025, 0.217, 0.890, 3.813]
bw_uncoalesced = [70.7, 70.0, 70.6, 73.2]
bw_coalesced   = [335.1, 154.3, 150.8, 140.8]
speedups       = [u / c for u, c in zip(t_uncoalesced, t_coalesced)]

matmul_N = [256, 512, 1024, 2048]
t_matmul = [0.056, 0.408, 3.190, 22.479]
gflops_matmul = [595.8, 658.0, 673.2, 764.3]

# 1. Transpose Execution Time Comparison
fig, ax = plt.subplots(figsize=(8.5, 5))
x = np.arange(len(transpose_N))
w = 0.35
b1 = ax.bar(x - w/2, t_uncoalesced, w, label="Uncoalesced (Naive)", color="#e63946")
b2 = ax.bar(x + w/2, t_coalesced, w, label="Coalesced (Shared Memory + Padding)", color="#2a9d8f")
ax.set_xticks(x)
ax.set_xticklabels([f"{n}x{n}" for n in transpose_N])
ax.set_xlabel("Matrix Size (N x N)")
ax.set_ylabel("Execution Time (ms) — Lower is Better")
ax.set_title("Matrix Transpose Execution Time: Uncoalesced vs Coalesced (RTX 4050)")
ax.legend()
for bars in (b1, b2):
    for bar in bars:
        h = bar.get_height()
        ax.annotate(f"{h:.3f}", xy=(bar.get_x() + bar.get_width()/2, h),
                    xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
plt.savefig("graphs/01_transpose_execution_time.png", dpi=150)
plt.close()

# 2. Transpose Effective Bandwidth & Speedup
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
b1 = ax1.bar(x - w/2, bw_uncoalesced, w, label="Uncoalesced", color="#e63946")
b2 = ax1.bar(x + w/2, bw_coalesced, w, label="Coalesced", color="#2a9d8f")
ax1.set_xticks(x)
ax1.set_xticklabels([f"{n}" for n in transpose_N])
ax1.set_xlabel("Matrix Size N")
ax1.set_ylabel("Effective Bandwidth (GB/s)")
ax1.set_title("Effective Memory Bandwidth (Higher is Better)")
ax1.legend()
for bars in (b1, b2):
    for bar in bars:
        h = bar.get_height()
        ax1.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width()/2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8.5)

ax2.plot(transpose_N, speedups, marker="o", linewidth=2.5, markersize=8, color="#1d3557")
ax2.set_xscale("log", base=2)
ax2.set_xticks(transpose_N)
ax2.set_xticklabels([str(n) for n in transpose_N])
ax2.set_xlabel("Matrix Size N")
ax2.set_ylabel("Speedup (Uncoalesced / Coalesced)")
ax2.set_title("Coalesced Transpose Speedup Factor")
ax2.set_ylim(0, max(speedups) + 1.0)
for n, sp in zip(transpose_N, speedups):
    ax2.annotate(f"{sp:.2f}x", xy=(n, sp), xytext=(0, 8), textcoords="offset points", ha="center", fontweight="bold")
plt.tight_layout()
plt.savefig("graphs/02_transpose_bandwidth_speedup.png", dpi=150)
plt.close()

# 3. Naive Matrix Multiplication Scaling
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
ax1.plot(matmul_N, t_matmul, marker="s", linewidth=2.5, markersize=8, color="#f4a261")
ax1.set_xticks(matmul_N)
ax1.set_xlabel("Matrix Size N (N x N)")
ax1.set_ylabel("Execution Time (ms)")
ax1.set_title("Naive MatMul Execution Time Scaling (O(N^3))")
for n, t in zip(matmul_N, t_matmul):
    ax1.annotate(f"{t:.3f} ms", xy=(n, t), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=9)

bars = ax2.bar([str(n) for n in matmul_N], gflops_matmul, color="#457b9d", width=0.5)
ax2.set_xlabel("Matrix Size N (N x N)")
ax2.set_ylabel("Throughput (GFLOPS)")
ax2.set_title("Naive MatMul Compute Throughput (Memory-Bound)")
ax2.set_ylim(0, 950)
for bar in bars:
    h = bar.get_height()
    ax2.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width()/2, h),
                 xytext=(0, 4), textcoords="offset points", ha="center", fontweight="bold", fontsize=9)
plt.tight_layout()
plt.savefig("graphs/03_matmul_scaling.png", dpi=150)
plt.close()

# 4. Default Lab Sizes Summary (NT=4096, NM=1024)
fig, ax = plt.subplots(figsize=(8, 4.8))
kernels = ["Transpose\nUncoalesced\n(N=4096)", "Transpose\nCoalesced\n(N=4096)", "Naive MatMul\n(N=1024)"]
times   = [1.902, 0.890, 3.181]
colors  = ["#e63946", "#2a9d8f", "#457b9d"]
bars = ax.bar(kernels, times, color=colors, width=0.5)
ax.set_ylabel("Execution Time (ms)")
ax.set_title("Experiment 6 Summary — Default Lab Sizes (RTX 4050 Laptop GPU)")
ax.set_ylim(0, 3.8)
for bar, t in zip(bars, times):
    ax.annotate(f"{t:.3f} ms", xy=(bar.get_x() + bar.get_width()/2, t),
                xytext=(0, 5), textcoords="offset points", ha="center", fontweight="bold")
plt.tight_layout()
plt.savefig("graphs/04_summary_comparison.png", dpi=150)
plt.close()

print("All 4 graphs generated successfully in graphs/!")
