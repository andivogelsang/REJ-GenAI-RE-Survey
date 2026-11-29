import matplotlib as mpl


# If you also use seaborn elsewhere, you can still apply this rc setup.
def apply_paper_style(
    font_family="STIXGeneral",
    title_size=16,
    label_size=14,
    tick_size=12,
    legend_size=12,
    edge_lw=0.8,
    grid_alpha=0.15,
    hatch_lw=1.0,
):
    mpl.rcParams.update({
        "font.family": font_family,
        "axes.titlesize": title_size,
        "axes.labelsize": label_size,
        "xtick.labelsize": tick_size,
        "ytick.labelsize": tick_size,
        "legend.fontsize": legend_size,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "black",
        "axes.linewidth": edge_lw,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "grid.alpha": grid_alpha,
        "hatch.linewidth": hatch_lw,
        "savefig.bbox": "tight",
    })


# --- Shared layout constants for horizontal bar charts ---
BAR_HEIGHT      = 0.35
ROW_SPACING     = 0.50
PER_TASK_HEIGHT = 0.40
MIN_FIG_HEIGHT  = 4.0


def figure_height_for_rows(n_rows: int,
                           per_row: float = PER_TASK_HEIGHT,
                           min_height: float = MIN_FIG_HEIGHT) -> float:
    return max(min_height, n_rows * per_row)


# --- Comparison (journal) figures ---
# Drawn at the journal's actual text width (sn-jnl: \textwidth = 372pt) so
# LaTeX includes them at ~1:1 scale and fonts print at their nominal size.
# The older 12-14in canvases were shrunk to ~37% on the page, which left the
# bars tiny next to the long tick labels.
PAPER_TEXT_WIDTH = 372 / 72.27  # inches

COMPARISON_FONT_SIZES = dict(
    title_size=9,
    label_size=8.5,
    tick_size=8,
    legend_size=7.5,
    hatch_lw=0.4,
)

# One row height for every comparison chart, so bar thickness and row
# spacing are identical across the yes/no, multi-select and diverging
# figures.
COMPARISON_PER_ROW_HEIGHT = 0.27
COMPARISON_FIXED_HEIGHT   = 0.75   # x-axis, legend, header annotations
# Low enough that a one-row chart (skills) is not stretched: its row band
# should be as tall as a row in every other comparison figure.
COMPARISON_MIN_HEIGHT     = 1.0

# Tick labels longer than this (characters) are wrapped onto several lines.
COMPARISON_LABEL_WRAP = 38


def comparison_figure_height(n_rows: int, per_row: float = COMPARISON_PER_ROW_HEIGHT) -> float:
    return max(COMPARISON_MIN_HEIGHT, n_rows * per_row + COMPARISON_FIXED_HEIGHT)


# --- Shared color choices (color-blind & print friendly) ---
COLORS = {
    "yes": "#0072B2",   # blue (Okabe-Ito)
    "no":  "#D55E00",   # vermillion (Okabe-Ito)

    # Ordered scales (center-out) for diverging plot
    # Usefulness: blues (light -> dark)
    "use_blues": ["#DCEBFA", "#B9D7F4", "#86B9E8", "#4E97D9", "#1F6FB5"],
    # Harmfulness: oranges (light -> dark)
    "harm_oranges": ["#FBE6C5", "#F6C98A", "#F0A34F", "#E07A1F", "#B85A0A"],

    # Ordered scale (low -> high) for GenAI usage-frequency / experience-
    # duration charts. Distinct hue from use_blues/harm_oranges so it isn't
    # mistaken for the usefulness/harmfulness encoding.
    "frequency_purples": ["#F2F0F7", "#CBC9E2", "#9E9AC8", "#756BB1", "#54278F"],
    # Catch-all category (e.g. tool-usage frequency's free-text "Other").
    "neutral_other": "#999999",

    # Round 1 / Round 2 legend swatches of every comparison chart. Neutral,
    # because they encode only the round, not an answer category.
    "round_swatch": "#808080",

    # Ordered scale (low -> high) for the RE-discipline self-assessed
    # experience chart (No Experience -> Beginner -> ... -> Expert). Distinct
    # hue from frequency_purples/use_blues/harm_oranges. Validated with the
    # dataviz skill's palette validator (5-step ordinal: monotone lightness,
    # single hue, light end clears 2:1 contrast against the chart surface).
    "experience_greens": ["#74C476", "#41AB5D", "#238B45", "#006D2C", "#00441B"],
}

# Round-distinguishing styling for grouped/paired bars (comparison plots).
# Category color (yes/no, use/harm) stays the encoding for *meaning*; round
# is encoded orthogonally via bar height/offset (see plotting.py) plus a
# lighter fill + dashed edge for the second round, so a black-and-white or
# colorblind reading still separates "round 1" from "round 2" bars.
ROUND_STYLES = {
    "round1": {"alpha": 1.0, "edgecolor": "black", "linestyle": "solid"},
    "round2": {"alpha": 0.55, "edgecolor": "black", "linestyle": "dashed"},
}
