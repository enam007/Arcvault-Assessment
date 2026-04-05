"""
Generate a PNG image of the LangGraph pipeline graph.

Uses matplotlib to draw the correct graph including conditional edges,
which LangGraph's built-in Mermaid renderer omits.

Usage:
    uv run python generate_graph_image.py

Output:
    outputs/graph.png
"""

from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe

Path("outputs").mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Graph definition (mirrors src/graph.py exactly)
# ---------------------------------------------------------------------------

# Node positions (x, y) — laid out vertically, conditional branch splits right
positions = {
    "__start__":       (0,  10),
    "ingest":          (0,   8),
    "classify_enrich": (0,   6),
    "route":           (0,   4),
    "escalation_check":(0,   2),
    "standard_queue":  (-2,  0),
    "escalation_queue":(2,   0),
    "__end__":         (0,  -2),
}

# (from, to, label, color)
edges = [
    ("__start__",       "ingest",           "",                  "#555"),
    ("ingest",          "classify_enrich",  "",                  "#555"),
    ("classify_enrich", "route",            "",                  "#555"),
    ("route",           "escalation_check", "",                  "#555"),
    ("escalation_check","standard_queue",   "escalated=False",   "#2e7d32"),
    ("escalation_check","escalation_queue", "escalated=True",    "#c62828"),
    ("standard_queue",  "__end__",          "",                  "#555"),
    ("escalation_queue","__end__",          "",                  "#555"),
]

# Node display labels and colors
node_labels = {
    "__start__":        "__start__",
    "ingest":           "ingest\n(Step 1: Assign ID + timestamp)",
    "classify_enrich":  "classify_enrich\n(Step 2+3: LLM → category, priority,\nconfidence, entities, summary)",
    "route":            "route\n(Step 4: category → queue mapping)",
    "escalation_check": "escalation_check\n(Step 6: rules + LLM intent)",
    "standard_queue":   "standard_queue\n(Step 5: write to JSON)",
    "escalation_queue": "escalation_queue\n(Step 5+6: write to JSON\n+ escalation flag)",
    "__end__":          "__end__",
}

node_colors = {
    "__start__":        "#e8eaf6",
    "ingest":           "#e3f2fd",
    "classify_enrich":  "#e8f5e9",
    "route":            "#fff8e1",
    "escalation_check": "#fce4ec",
    "standard_queue":   "#e8f5e9",
    "escalation_queue": "#ffebee",
    "__end__":          "#e8eaf6",
}

# ---------------------------------------------------------------------------
# Draw
# ---------------------------------------------------------------------------

fig, ax = plt.subplots(figsize=(12, 14))
ax.set_xlim(-4, 4)
ax.set_ylim(-3.5, 11.5)
ax.axis("off")
ax.set_facecolor("#fafafa")
fig.patch.set_facecolor("#fafafa")

# Draw edges first (behind nodes)
for (src, dst, label, color) in edges:
    x1, y1 = positions[src]
    x2, y2 = positions[dst]

    ax.annotate(
        "",
        xy=(x2, y2 + 0.45),
        xytext=(x1, y1 - 0.45),
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=1.8,
            connectionstyle="arc3,rad=0.0",
        ),
    )

    if label:
        mx = (x1 + x2) / 2 + (0.3 if x2 > x1 else -0.3)
        my = (y1 + y2) / 2
        ax.text(
            mx, my, label,
            fontsize=8, color=color, fontweight="bold",
            ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color, lw=1),
        )

# Draw nodes
for node_id, (x, y) in positions.items():
    label = node_labels[node_id]
    color = node_colors[node_id]

    box = mpatches.FancyBboxPatch(
        (x - 1.7, y - 0.4), 3.4, 0.8,
        boxstyle="round,pad=0.1",
        linewidth=1.5,
        edgecolor="#9e9e9e",
        facecolor=color,
        zorder=3,
    )
    ax.add_patch(box)

    ax.text(
        x, y, label,
        ha="center", va="center",
        fontsize=8.5,
        zorder=4,
        multialignment="center",
    )

ax.set_title(
    "ArcVault Triage Pipeline — LangGraph State Machine",
    fontsize=14, fontweight="bold", pad=15,
)

plt.tight_layout()
plt.savefig("outputs/graph.png", dpi=150, bbox_inches="tight", facecolor="#fafafa")
plt.close()

print("Graph image saved to outputs/graph.png")
