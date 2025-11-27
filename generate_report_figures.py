import math
import pathlib

import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
IMG_DIR = ROOT / "report_images"
IMG_DIR.mkdir(exist_ok=True)

# Configure fonts so Chinese text renders correctly
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def plot_tolerance_vs_iterations():
    tolerances = ["1e-4", "1e-6", "1e-10"]
    methods = ["二分法", "牛顿法", "弦截法"]
    data = np.array([
        [12, 17, 34],   # bisection
        [4, 6, 8],      # newton
        [6, 9, 12],     # secant
    ])

    width = 0.25
    x = np.arange(len(tolerances))

    fig, ax = plt.subplots(figsize=(8, 5))
    for idx, method in enumerate(methods):
        ax.bar(x + (idx - 1) * width, data[idx], width, label=method)

    ax.set_xticks(x)
    ax.set_xticklabels(tolerances)
    ax.set_xlabel("容差阈值")
    ax.set_ylabel("迭代次数")
    ax.set_title("不同容差下三种算法的迭代次数对比")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.3)

    fig.tight_layout()
    fig.savefig(IMG_DIR / "tolerance_vs_iterations.png", dpi=200)
    plt.close(fig)


def plot_newton_failure_cases():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    # Case 1: cycle for f(x)=x^3-2x+2
    ax = axes[0]
    x = np.linspace(-0.5, 1.2, 400)
    y = x ** 3 - 2 * x + 2
    ax.plot(x, y, label=r"$f(x)=x^3-2x+2$")
    ax.axhline(0, color="k", linewidth=0.8)
    ax.axvline(0, color="k", linewidth=0.8, linestyle=":")
    ax.set_title("牛顿法循环：x0=0")
    points = [0.0, 1.0, 0.0]
    for idx in range(len(points) - 1):
        ax.annotate(
            "",
            xy=(points[idx + 1], 0),
            xytext=(points[idx], 0),
            arrowprops=dict(arrowstyle="->", color="tab:red", lw=2),
        )
    ax.scatter(points, [0, 0, 0], color="tab:red")
    ax.text(0, 0.3, "x0=0", color="tab:red")
    ax.text(1, 0.3, "x1=1", color="tab:red")
    ax.set_xlim(-0.4, 1.1)
    ax.set_ylim(-1, 3.5)
    ax.legend()

    # Case 2: divergence for f(x)=x^3-x-1
    ax = axes[1]
    x = np.linspace(-2, 2, 400)
    y = x ** 3 - x - 1
    ax.plot(x, y, label=r"$f(x)=x^3-x-1$")
    ax.axhline(0, color="k", linewidth=0.8)
    crit = 1 / math.sqrt(3)
    ax.axvline(crit, color="tab:green", linestyle="--", label=r"$f'(x)=0$")
    ax.set_title("导数接近零导致发散：x0=0.6")
    ax.scatter([0.6], [0], color="tab:red")
    ax.annotate(
        "第一步跳到-9.4",
        xy=(0.6, 0),
        xytext=(-0.5, 2.5),
        arrowprops=dict(arrowstyle="->", color="tab:red"),
        color="tab:red",
    )
    ax.set_xlim(-2, 2)
    ax.set_ylim(-3, 3)
    ax.legend()

    fig.tight_layout()
    fig.savefig(IMG_DIR / "newton_failure_cases.png", dpi=200)
    plt.close(fig)


def main():
    plot_tolerance_vs_iterations()
    plot_newton_failure_cases()


if __name__ == "__main__":
    main()

