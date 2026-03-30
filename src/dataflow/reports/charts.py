"""Chart generation using matplotlib, returned as base64-encoded PNGs."""

from __future__ import annotations

import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _fig_to_base64(fig: plt.Figure) -> str:
    """Convert a matplotlib figure to a base64-encoded PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=100, facecolor="#1e1e2e")
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return f"data:image/png;base64,{encoded}"


def create_bar_chart(
    labels: list[str],
    values: list[float],
    title: str = "Bar Chart",
    color: str = "#89b4fa",
    ylabel: str = "",
) -> str:
    """Create a horizontal bar chart and return as base64 PNG."""
    fig, ax = plt.subplots(figsize=(8, max(3, len(labels) * 0.5)))
    fig.patch.set_facecolor("#1e1e2e")
    ax.set_facecolor("#1e1e2e")

    bars = ax.barh(labels, values, color=color, edgecolor="#45475a")
    ax.set_title(title, color="#cdd6f4", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel(ylabel, color="#a6adc8")
    ax.tick_params(colors="#a6adc8")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#45475a")
    ax.spines["left"].set_color("#45475a")

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_width() + max(values) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{val:,.0f}",
            va="center",
            color="#cdd6f4",
            fontsize=10,
        )

    plt.tight_layout()
    return _fig_to_base64(fig)


def create_pie_chart(
    labels: list[str],
    values: list[float],
    title: str = "Distribution",
) -> str:
    """Create a pie chart and return as base64 PNG."""
    colors = ["#89b4fa", "#a6e3a1", "#f9e2af", "#fab387", "#f38ba8", "#cba6f7", "#89dceb"]
    fig, ax = plt.subplots(figsize=(6, 6))
    fig.patch.set_facecolor("#1e1e2e")
    ax.set_facecolor("#1e1e2e")

    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        autopct="%1.1f%%",
        colors=colors[: len(labels)],
        textprops={"color": "#cdd6f4"},
        pctdistance=0.8,
    )
    for text in autotexts:
        text.set_fontsize(9)

    ax.set_title(title, color="#cdd6f4", fontsize=14, fontweight="bold", pad=15)
    plt.tight_layout()
    return _fig_to_base64(fig)


def create_line_chart(
    x_values: list,
    y_values: list[float],
    title: str = "Trend",
    xlabel: str = "",
    ylabel: str = "",
    color: str = "#89b4fa",
) -> str:
    """Create a line chart and return as base64 PNG."""
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.patch.set_facecolor("#1e1e2e")
    ax.set_facecolor("#1e1e2e")

    ax.plot(x_values, y_values, color=color, linewidth=2, marker="o", markersize=4)
    ax.fill_between(x_values, y_values, alpha=0.15, color=color)
    ax.set_title(title, color="#cdd6f4", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel(xlabel, color="#a6adc8")
    ax.set_ylabel(ylabel, color="#a6adc8")
    ax.tick_params(colors="#a6adc8")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#45475a")
    ax.spines["left"].set_color("#45475a")
    ax.grid(True, alpha=0.2, color="#45475a")

    plt.tight_layout()
    return _fig_to_base64(fig)
