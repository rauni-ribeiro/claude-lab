"""
tools/chart.py
--------------
Generates an interactive HTML comparison chart for Ben's stack analysis.

Uses Plotly — runs entirely locally, no API cost.
Output: outputs/<project_name>_comparison.html — opens in any browser.

Two panels:
  Left  → Monthly cost per stack (bar chart, lower = greener)
  Right → Performance vs Longevity bubble chart (bigger bubble = lower cost)
"""

import os
import webbrowser
import plotly.graph_objects as go
from plotly.subplots import make_subplots


OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")


def generate_comparison_chart(project_name: str, stacks: list) -> str:
    """
    Parameters
    ----------
    project_name : str
    stacks : list of dicts, each with:
        - name              (str)
        - monthly_cost_usd  (float)
        - performance_score (int, 1-10)
        - longevity_score   (int, 1-10)
        - notes             (str, optional)

    Returns
    -------
    Absolute path to the generated HTML file.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    names      = [s["name"] for s in stacks]
    costs      = [s["monthly_cost_usd"] for s in stacks]
    perf       = [s["performance_score"] for s in stacks]
    longevity  = [s["longevity_score"] for s in stacks]
    notes      = [s.get("notes", "") for s in stacks]

    # Color: green for cheapest, red for most expensive
    max_cost = max(costs) if max(costs) > 0 else 1
    bar_colors = [
        f"rgba({int(200 * (c / max_cost))}, {int(200 * (1 - c / max_cost))}, 80, 0.85)"
        for c in costs
    ]

    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Monthly Cost (USD) — Lower is Better",
                        "Performance vs Longevity — Bigger Bubble = Cheaper"),
        horizontal_spacing=0.12,
    )

    # ── Left: Cost bar chart ──────────────────────────────────────────────
    fig.add_trace(
        go.Bar(
            x=names,
            y=costs,
            marker_color=bar_colors,
            text=[f"${c:.2f}" if c > 0 else "FREE" for c in costs],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>$%{y:.2f}/mo<br><extra></extra>",
            showlegend=False,
        ),
        row=1, col=1,
    )

    # ── Right: Bubble chart — perf vs longevity, size = inverse cost ─────
    # Bubble size: cheapest stack gets biggest bubble
    max_c = max(costs) if max(costs) > 0 else 1
    bubble_sizes = [max(15, 60 - int((c / max_c) * 50)) for c in costs]

    fig.add_trace(
        go.Scatter(
            x=perf,
            y=longevity,
            mode="markers+text",
            marker=dict(
                size=bubble_sizes,
                color=bar_colors,
                line=dict(width=1, color="white"),
            ),
            text=names,
            textposition="top center",
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Performance: %{x}/10<br>"
                "Longevity: %{y}/10<br>"
                "<extra></extra>"
            ),
            showlegend=False,
        ),
        row=1, col=2,
    )

    # ── Layout ────────────────────────────────────────────────────────────
    fig.update_layout(
        title=dict(
            text=f"<b>Ben's Stack Analysis</b> — {project_name}",
            font=dict(size=22, color="#1a1a2e"),
            x=0.5,
        ),
        paper_bgcolor="#0f0f23",
        plot_bgcolor="#1a1a2e",
        font=dict(color="#e0e0e0", family="Courier New, monospace"),
        height=520,
        margin=dict(t=100, b=60, l=60, r=60),
    )

    fig.update_xaxes(gridcolor="#2a2a3e", zerolinecolor="#2a2a3e")
    fig.update_yaxes(gridcolor="#2a2a3e", zerolinecolor="#2a2a3e")

    fig.update_xaxes(title_text="Stack", row=1, col=1)
    fig.update_yaxes(title_text="$/month", row=1, col=1)
    fig.update_xaxes(title_text="Performance Score (1-10)", row=1, col=2)
    fig.update_yaxes(title_text="Longevity Score (1-10)", row=1, col=2)

    safe_name = project_name.lower().replace(" ", "_")
    out_path  = os.path.abspath(os.path.join(OUTPUT_DIR, f"{safe_name}_comparison.html"))
    fig.write_html(out_path)
    webbrowser.open(f"file://{out_path}")

    return out_path
