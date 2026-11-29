"""Plotting functions shared by the round-1, round-2, and comparison reports.

Each public function takes `rounds: list[tuple[str, pd.DataFrame]]` instead
of a single DataFrame. With exactly one round, it dispatches to a private
`_..._single()` implementation that is untouched from the original
Survey_RE_and_AI.ipynb logic (just referencing style.py/labels.py constants
instead of notebook-global ones) — this is what guarantees round-1 output
stays byte-identical to the published REFSQ figures. With two rounds, bars
are drawn grouped/paired per item: the row band each item occupies is split
across rounds, using the same color per category (Yes/No, usefulness/
harmfulness) and a round-specific alpha/edge style from style.ROUND_STYLES
so round 1 vs. round 2 stays distinguishable without changing what a color
means.
"""

import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import transforms
from matplotlib.legend_handler import HandlerTuple
from matplotlib.patches import Patch

from . import labels, style

USEFULNESS_LABELS = [
    'Extremely useful', 'Very useful', 'Moderately useful',
    'Slightly useful', 'Not useful at all'
]
HARMFULNESS_LABELS = [
    'Extremely harmful', 'Very harmful', 'Moderately harmful',
    'Slightly harmful', 'Not harmful at all'
]

# From center (near 0%) outward
USE_CENTER_OUT = ['Not useful at all', 'Slightly useful', 'Moderately useful', 'Very useful', 'Extremely useful']
HARM_CENTER_OUT = ['Not harmful at all', 'Slightly harmful', 'Moderately harmful', 'Very harmful', 'Extremely harmful']


def _percent_counts(series: pd.Series, categories: list[str], exclude="I don't know") -> pd.Series:
    series = series[series != exclude]
    counts = series.value_counts().reindex(categories).fillna(0)
    return (counts / counts.sum() * 100) if counts.sum() > 0 else counts


def _round_offsets(n_rounds: int, base_height: float) -> tuple[float, list[float]]:
    """(bar_height, y-offsets), one offset per round.

    With one round, bar_height == base_height and offset == 0 — the exact
    single-round layout. With N>1 rounds, the row band is split into N
    equal sub-bars centered on the row.
    """
    if n_rounds == 1:
        return base_height, [0.0]
    bar_height = base_height / n_rounds
    offsets = [(i - (n_rounds - 1) / 2) * bar_height for i in range(n_rounds)]
    return bar_height, offsets


def _round_style(round_label: str, n_rounds: int) -> dict:
    # Only differentiate rounds visually when there's actually more than one
    # in the same chart — a standalone round-2 report shouldn't render
    # faded/dashed just because that's how it looks *next to* round 1.
    if n_rounds == 1:
        return {"alpha": 1.0, "edgecolor": "black", "linestyle": "solid"}
    key = round_label.lower().replace(" ", "")
    return style.ROUND_STYLES.get(key, {"alpha": 1.0, "edgecolor": "black", "linestyle": "solid"})


# ---------------------------------------------------------------------------
# Significance markers — shared by every comparison (multi-round) chart.
# `significant_items` is None when significance wasn't computed for a chart
# (e.g. single-round reports, or a family reports.py doesn't test); passing
# an explicit (possibly empty) set marks the chart as "tested" and shows the
# caption regardless of whether anything reached significance.
# ---------------------------------------------------------------------------

def _significance_marker(item: str, significant_items: set[str] | None) -> str:
    if significant_items is not None and item in significant_items:
        return "*"
    return ""


def _finalize_significance_marks(ax, item_order: list[str], significant_items: set[str] | None) -> None:
    """Bold the y-tick labels already suffixed via `_significance_marker`.
    No-op if significance wasn't computed for this chart.

    The convention itself (bold + trailing * = q < 0.05, FDR-corrected within
    family) is explained in the paper's figure captions rather than in an
    extra line under every chart, which cost height and — being the widest
    text element — often set the figure width.
    """
    if significant_items is None:
        return
    for text, item in zip(ax.get_yticklabels(), item_order):
        if item in significant_items:
            text.set_fontweight('bold')


# ---------------------------------------------------------------------------
# Layout helpers for comparison (multi-round) charts, which are drawn at the
# paper's text width (see style.PAPER_TEXT_WIDTH).
# ---------------------------------------------------------------------------

# Conventions shared by *all* comparison charts, so the yes/no, multi-select
# and diverging figures read the same way:
#   - rows run top-down in reading order (largest / first item at the top);
#   - within a row, Round 1 sits above Round 2;
#   - Round 1 is solid, Round 2 the same color lighter with a dashed edge;
#   - per-bar n in a column right of the axes;
#   - significant items: bold label with a trailing marker;
#   - one-row legend centered on the figure, above the plot.

def _comparison_figure(n_rows: int, width: float | None = None):
    # Constrained layout keeps tick labels, legend and n column inside the
    # requested canvas, so the saved PDF really is `width` wide and LaTeX
    # doesn't rescale it.
    return plt.subplots(
        figsize=(width or style.PAPER_TEXT_WIDTH, style.comparison_figure_height(n_rows)),
        layout='constrained',
    )


def _wrap(label: str, width: int = style.COMPARISON_LABEL_WRAP) -> str:
    return textwrap.fill(label, width=width, break_on_hyphens=False)


def _tick_label(item: str, marker: str = "") -> str:
    """Wrapped tick label with an optional significance marker appended to
    its last line, so the marker never forces an extra line on its own."""
    wrapped = _wrap(item)
    return f"{wrapped} {marker}" if marker else wrapped


# Catch-all answer options are listed last regardless of their share, so
# they don't interrupt the ranking of the substantive options.
_CATCH_ALL_PREFIXES = ("other", "i don't see any", "i don’t see any")


def _is_catch_all(label: str) -> bool:
    return label.strip().lower().startswith(_CATCH_ALL_PREFIXES)


def _round_legend_handle(round_label: str, rstyle: dict, facecolor: str | None = None) -> Patch:
    # Neutral gray by default: next to colored category swatches it signals
    # "this entry encodes the round only". Single-color charts pass their bar
    # color instead, so the legend shows exactly what the bars look like.
    return Patch(facecolor=facecolor or style.COLORS["round_swatch"], linewidth=0.5,
                 label=round_label, **rstyle)


def _comparison_legend(fig, handles: list, labels_: list[str], **kwargs) -> None:
    # Figure-level ("outside") legend: centered on the whole figure and
    # reserved space by constrained layout, so it can't spill past the
    # text width the way an axes-anchored one did.
    fig.legend(
        handles, labels_,
        loc='outside upper center',
        ncol=len(handles),
        frameon=False,
        title=None,
        **_COMPACT_LEGEND,
        **kwargs,
    )


def _set_wrapped_yticklabels(ax, labels_: list[str]) -> None:
    ax.set_yticklabels(labels_)
    # Tighter line spacing and true vertical centering, so a two-line label
    # stays within its row band instead of drifting into the next one.
    for text in ax.get_yticklabels():
        text.set_linespacing(1.0)
        text.set_verticalalignment('center')


_N_COLUMN_STYLE = dict(fontsize=6.5, color='0.3')

# Narrower swatches/gaps than matplotlib's defaults, so a one-row legend
# fits inside the text width.
_COMPACT_LEGEND = dict(handlelength=1.5, handletextpad=0.4, columnspacing=0.8)


def _annotate_n_column(ax, y_by_round: list, n_text_by_round: list, header: str) -> None:
    """Per-bar sample sizes in a narrow column right of the axes.

    Replaces the old "(Round 1 n=.., Round 2 n=..)" tick-label suffix, which
    made the labels several times wider than the bars. Each number sits level
    with its own round's sub-bar, so the round is identified by position.
    """
    trans = transforms.blended_transform_factory(ax.transAxes, ax.transData)
    for ys, texts in zip(y_by_round, n_text_by_round):
        for y, text in zip(ys, texts):
            ax.text(1.015, y, text, transform=trans, ha='left', va='center', clip_on=False, **_N_COLUMN_STYLE)
    ax.annotate(header, xy=(1.015, 1.0), xycoords='axes fraction', xytext=(0, 2),
                textcoords='offset points', ha='left', va='bottom', **_N_COLUMN_STYLE)


# ---------------------------------------------------------------------------
# Categorical percentage (stacked horizontal bar) — Yes/No charts (usage,
# skills) and ordinal single-choice charts (tool-usage frequency, GenAI
# experience) all share this: one or more items, each a 100%-stacked bar
# over a fixed, ordered set of categories.
#
# `rounds` dataframes must be indexed by a *category-free* item key (e.g.
# "Elicitation", not "Elicitation (n=64)") — the multi-round path aligns
# rounds on that index, so baking a round-specific n into it would make
# every item look round-unique and silently break pairing. Per-item,
# per-round n instead travels in a dedicated 'n' column and is rendered
# into the tick label (single round) or combined into it per round
# (comparison), so it never has to participate in alignment.
# ---------------------------------------------------------------------------

def _plot_stacked_percentage_barh_single(
    plot_df: pd.DataFrame,   # index = item key (no n); columns = categories + 'n'
    categories: list[str],
    colors: list[str],
    xlabel: str,
    savepath: str,
):
    n_tasks = len(plot_df)
    fig_height = style.figure_height_for_rows(n_tasks)
    fig, ax = plt.subplots(figsize=(12, fig_height))
    y_pos = np.arange(n_tasks) * style.ROW_SPACING

    left_vals = np.zeros(n_tasks)
    for cat, color in zip(categories, colors):
        vals = plot_df[cat].to_numpy()
        ax.barh(y_pos, vals, left=left_vals, color=color,
                height=style.BAR_HEIGHT, edgecolor='black', linewidth=0.8, label=cat)
        left_vals += vals

    # In-bar labels (percent, no decimals)
    for i, row in enumerate(plot_df[categories].to_numpy()):
        x_left = 0.0
        for width_val in row:
            if width_val > 0:
                ax.text(x_left + width_val / 2, y_pos[i], f"{width_val:.0f}%",
                        ha='center', va='center', fontsize=14, color='white')
                x_left += width_val

    y_labels = [f"{item} (n={int(n)})" for item, n in zip(plot_df.index, plot_df['n'])]
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels)
    ax.set_xlabel(xlabel)
    ax.set_xlim(0, 100)
    ax.set_xticks(np.arange(0, 101, 20))

    ax.xaxis.grid(True)
    ax.yaxis.grid(False)
    ax.legend(
        loc='lower center',
        bbox_to_anchor=(0.5, 1.10),
        ncol=min(len(categories), 3),
        frameon=False,
        title=None
    )

    plt.tight_layout()
    plt.savefig(savepath, format=savepath.split('.')[-1], bbox_inches="tight")
    plt.show()


def plot_stacked_percentage_barh(
    rounds: list[tuple[str, pd.DataFrame]],
    categories: list[str],
    colors: list[str],
    savepath: str,
    xlabel: str = 'Percentage of Respondents',
    significant_items: set[str] | None = None,
    width: float | None = None,
):
    if len(rounds) == 1:
        _, df = rounds[0]
        return _plot_stacked_percentage_barh_single(df, categories, colors, xlabel, savepath)

    n_rounds = len(rounds)

    item_order = list(rounds[0][1].index)
    for _, df in rounds[1:]:
        item_order += [item for item in df.index if item not in item_order]
    n_tasks = len(item_order)

    fig, ax = _comparison_figure(n_tasks, width)
    base_y = np.arange(n_tasks) * style.ROW_SPACING
    bar_height, offsets = _round_offsets(n_rounds, style.BAR_HEIGHT)

    round_handles = []
    n_by_item = {item: {} for item in item_order}
    for r_idx, (round_label, df) in enumerate(rounds):
        df = df.reindex(item_order)
        y_pos = base_y + offsets[r_idx]
        rstyle = _round_style(round_label, n_rounds)
        left_vals = np.zeros(n_tasks)
        for cat, color in zip(categories, colors):
            vals = df[cat].fillna(0.0).to_numpy()
            ax.barh(y_pos, vals, left=left_vals, color=color,
                    height=bar_height, linewidth=0.5,
                    label=(cat if r_idx == 0 else None), **rstyle)
            left_vals += vals
        round_handles.append(_round_legend_handle(round_label, rstyle))
        for item, n in zip(item_order, df['n']):
            n_by_item[item][round_label] = 0 if pd.isna(n) else int(n)

    ax.set_yticks(base_y)
    _set_wrapped_yticklabels(ax, [_tick_label(item, _significance_marker(item, significant_items))
                                  for item in item_order])
    ax.set_xlabel(xlabel)
    ax.set_xlim(0, 100)
    ax.set_xticks(np.arange(0, 101, 25))
    ax.invert_yaxis()  # first item and Round 1 on top

    ax.xaxis.grid(True)
    ax.yaxis.grid(False)
    _finalize_significance_marks(ax, item_order, significant_items)
    _annotate_n_column(
        ax,
        [base_y + off for off in offsets],
        [[str(n_by_item[item].get(rl, 0)) for item in item_order] for rl, _ in rounds],
        header="n",
    )

    handles, legend_labels = ax.get_legend_handles_labels()
    handles += round_handles
    legend_labels += [h.get_label() for h in round_handles]
    _comparison_legend(fig, handles, legend_labels)

    plt.savefig(savepath, format=savepath.split('.')[-1], bbox_inches="tight")
    plt.show()


# ---------------------------------------------------------------------------
# "Percentage of Yes" horizontal bar (prevention / threats / training
# charts). Both single-round and multi-round comparison show percentage of
# that round's respondents (with n given alongside), so single-round and
# comparison figures for the same block read on the same axis.
# ---------------------------------------------------------------------------

def _count_column(s: pd.Series) -> int:
    non_null = s.dropna()
    unique_vals = set(non_null.unique())
    # If values other than Yes/No exist -> count all non-NaN
    if not unique_vals.issubset({'Yes', 'No'}):
        return non_null.shape[0]
    # Otherwise -> count only "Yes"
    return (s == 'Yes').sum()


def _plot_yes_counts_barh_single(
    df: pd.DataFrame,
    ylabel: str,
    label_func,
    savepath: str
):
    counts = df.apply(_count_column).sort_values(ascending=False)

    # Global respondent count (at least one non-null across all columns)
    n_responses = df.dropna(how="all").shape[0]
    pct = (counts / n_responses * 100) if n_responses else counts.astype(float)

    labels_ = [label_func(col) for col in counts.index]

    n = len(labels_)
    fig_height = style.figure_height_for_rows(n)
    fig, ax = plt.subplots(figsize=(12, fig_height))
    # shrink bar area, enlarge label area
    fig.subplots_adjust(left=0.5, right=0.82)
    y_pos = np.arange(n) * style.ROW_SPACING

    ax.barh(
        y=y_pos,
        width=pct.values,
        height=style.BAR_HEIGHT,
        color="white",
        edgecolor="black",
        linewidth=0.8
    )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels_)
    ax.set_xlabel(f'Percentage of Respondents (n={n_responses})')
    ax.set_xlim(0, 100)
    ax.set_xticks(np.arange(0, 101, 20))
    ax.set_ylabel(ylabel)

    ax.xaxis.grid(True)
    ax.yaxis.grid(False)

    plt.savefig(savepath, format=savepath.split('.')[-1])
    plt.show()


def plot_yes_counts_barh(
    rounds: list[tuple[str, pd.DataFrame]],
    ylabel: str | None,
    label_func,
    savepath: str,
    significant_items: set[str] | None = None,
    width: float | None = None,
    x_max: int | None = None,
):
    """`ylabel` is drawn in comparison charts only when given (the paper's
    RQ figures pass None and let the caption name the rows). `x_max` fixes
    the x-axis end so several multi-select figures share one scale; by
    default it is the next multiple of 10 above the largest bar."""
    if len(rounds) == 1:
        _, df = rounds[0]
        return _plot_yes_counts_barh_single(df, ylabel, label_func, savepath)

    # Rounds differ in total respondents (e.g. round 1 n=150 vs round 2
    # n=79), so raw "yes" counts aren't comparable side by side — convert
    # each round to a percentage of that round's own respondent count.
    n_rounds = len(rounds)
    per_round = []  # (round_label, {item_label: pct_of_round}, n_responses)
    for round_label, df in rounds:
        raw_counts = df.apply(_count_column)
        n_responses = df.dropna(how="all").shape[0]
        by_label = {
            label_func(col): (float(v) / n_responses * 100 if n_responses else 0.0)
            for col, v in raw_counts.items()
        }
        per_round.append((round_label, by_label, n_responses))

    anchor_label, anchor_counts, _ = per_round[0]
    item_order = sorted(anchor_counts, key=lambda k: anchor_counts[k], reverse=True)
    for _, counts, _ in per_round[1:]:
        extras = [k for k in counts if k not in item_order]
        item_order += sorted(extras, key=lambda k: counts[k], reverse=True)
    # Stable sort: ranking kept, catch-all options moved to the end.
    item_order.sort(key=_is_catch_all)

    n = len(item_order)
    fig, ax = _comparison_figure(n, width)
    base_y = np.arange(n) * style.ROW_SPACING
    bar_height, offsets = _round_offsets(n_rounds, style.BAR_HEIGHT)

    # These are multi-select shares that rarely exceed ~60%, so a fixed
    # 0-100 axis left the right half of every chart empty. Cut at the next
    # multiple of 10 above the largest bar instead, unless the caller fixes
    # a shared end.
    max_pct = max((v for _, counts, _ in per_round for v in counts.values()), default=0.0)
    auto_max = min(100, int(np.ceil((max_pct + 2) / 10.0)) * 10)
    x_max = max(x_max or 0, auto_max)

    round_handles = []
    for r_idx, (round_label, counts, n_responses) in enumerate(per_round):
        values = np.array([counts.get(item, 0.0) for item in item_order])
        y_pos = base_y + offsets[r_idx]
        rstyle = _round_style(round_label, n_rounds)
        # Same blue as the "Yes" segments of the stacked yes/no charts: both
        # show the share of respondents answering yes / selecting the option.
        ax.barh(y=y_pos, width=values, height=bar_height, color=style.COLORS["yes"],
                linewidth=0.5, **rstyle)
        round_handles.append(_round_legend_handle(round_label, rstyle, facecolor=style.COLORS["yes"]))

    ax.set_yticks(base_y)
    _set_wrapped_yticklabels(ax, [_tick_label(item, _significance_marker(item, significant_items))
                                  for item in item_order])
    ax.set_xlabel('Percentage of Respondents')
    ax.set_xlim(0, x_max)
    ax.set_xticks(np.arange(0, x_max + 1, 10))
    ax.invert_yaxis()  # largest share and Round 1 on top
    if ylabel:
        ax.set_ylabel(ylabel)

    ax.xaxis.grid(True)
    ax.yaxis.grid(False)
    _finalize_significance_marks(ax, item_order, significant_items)
    # Multi-select shares are relative to everyone who answered the block,
    # so n is the same in every row; still shown per bar so all comparison
    # figures carry n in the same place.
    _annotate_n_column(
        ax,
        [base_y + off for off in offsets],
        [[str(n_responses)] * n for _, _, n_responses in per_round],
        header="n",
    )
    _comparison_legend(fig, round_handles, [h.get_label() for h in round_handles])

    plt.savefig(savepath, format=savepath.split('.')[-1], bbox_inches="tight")
    plt.show()


# ---------------------------------------------------------------------------
# Diverging usefulness / harmfulness (stacked horizontal, center-out)
# ---------------------------------------------------------------------------

def _plot_diverging_usefulness_harmfulness_single(
    df: pd.DataFrame,
    scale1_key: str = "Scale 1",
    scale2_key: str = "Scale 2",
    exclude_value: str = "I don't know",
    width: float = 14.0,
    show_legend: bool = True,
    savepath: str | None = None
):
    use_cols = [c for c in df.columns if scale1_key in c]
    harm_cols = [c for c in df.columns if scale2_key in c]

    use_data = {labels.extract_task_name(c): _percent_counts(df[c], USEFULNESS_LABELS, exclude_value) for c in use_cols}
    harm_data = {labels.extract_task_name(c): _percent_counts(df[c], HARMFULNESS_LABELS, exclude_value) for c in harm_cols}

    use_df = pd.DataFrame(use_data).T
    harm_df = pd.DataFrame(harm_data).T

    common_tasks = use_df.index.intersection(harm_df.index)
    use_df, harm_df = use_df.loc[common_tasks], harm_df.loc[common_tasks]

    useful_share = use_df[['Extremely useful', 'Very useful']].sum(axis=1)
    order_idx = useful_share.sort_values(ascending=False).index
    use_df, harm_df = use_df.loc[order_idx], harm_df.loc[order_idx]

    n_tasks = len(use_df)
    fig_height = style.figure_height_for_rows(n_tasks)
    fig, ax = plt.subplots(figsize=(width, fig_height))

    # shrink bar area, enlarge label area
    fig.subplots_adjust(left=0.5, right=0.82)

    y_pos = np.arange(n_tasks) * style.ROW_SPACING

    use_colors = style.COLORS["use_blues"]
    harm_colors = style.COLORS["harm_oranges"]

    hatch_use = "///"
    hatch_harm = "..."

    neg_cum = np.zeros(n_tasks)
    for cat, color in zip(USE_CENTER_OUT, use_colors):
        vals = use_df[cat].to_numpy()
        ax.barh(
            y_pos, -vals, left=-neg_cum,
            color=color, height=style.BAR_HEIGHT,
            edgecolor='black', linewidth=0.8,
            hatch=hatch_use
        )
        neg_cum += vals

    pos_cum = np.zeros(n_tasks)
    for cat, color in zip(HARM_CENTER_OUT, harm_colors):
        vals = harm_df[cat].to_numpy()
        ax.barh(
            y_pos, vals, left=pos_cum,
            color=color, height=style.BAR_HEIGHT,
            edgecolor='black', linewidth=0.8,
            hatch=hatch_harm
        )
        pos_cum += vals

    # Per-item valid counts (exclude "I don't know"). Usefulness and
    # harmfulness are separate questions per task and are answered by
    # different numbers of respondents, so each gets its own n.
    def _valid_counts(cols: list[str]) -> dict[str, int]:
        return {
            labels.extract_task_name(c): int(df[c][~df[c].isin([exclude_value])].notna().sum())
            for c in cols
        }

    use_valid_counts = _valid_counts(use_cols)
    harm_valid_counts = _valid_counts(harm_cols)

    y_labels = [
        f"{task} (use n={use_valid_counts.get(task, 0)}, harm n={harm_valid_counts.get(task, 0)})"
        for task in use_df.index
    ]
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels)

    ax.set_xlabel('Percentage of Respondents')
    ax.axvline(0, linewidth=1.2, color='black')  # slightly stronger centerline
    ax.set_xlim(-100, 100)
    ax.set_xticks(np.arange(-100, 101, 20))
    ax.set_xticklabels([str(abs(int(x))) for x in ax.get_xticks()])
    ax.invert_yaxis()

    # Side annotations (critical for B/W print + caption ambiguity)
    ax.text(0.01, 1.02, "← Usefulness", transform=ax.transAxes, ha="left", va="bottom")
    ax.text(0.99, 1.02, "Harmfulness →", transform=ax.transAxes, ha="right", va="bottom")

    ax.xaxis.grid(True)
    ax.yaxis.grid(False)

    if show_legend:
        use_handles = [
            Patch(facecolor=c, edgecolor='black', linewidth=0.8, hatch=hatch_use, label=f"Usefulness: {l}")
            for l, c in zip(USE_CENTER_OUT, use_colors)
        ]
        harm_handles = [
            Patch(facecolor=c, edgecolor='black', linewidth=0.8, hatch=hatch_harm, label=f"Harmfulness: {l}")
            for l, c in zip(HARM_CENTER_OUT, harm_colors)
        ]

        legend_handles = use_handles + harm_handles
        ax.legend(
            legend_handles,
            [h.get_label() for h in legend_handles],
            loc='lower center',
            bbox_to_anchor=(0.5, 1.12),
            ncol=2,
            frameon=False,
            title=None,
            fontsize=9
        )

    if savepath:
        plt.savefig(savepath, format=savepath.split('.')[-1], bbox_inches="tight")
    plt.show()


def plot_diverging_usefulness_harmfulness(
    rounds: list[tuple[str, pd.DataFrame]],
    scale1_key: str = "Scale 1",
    scale2_key: str = "Scale 2",
    exclude_value: str = "I don't know",
    width: float = 14.0,  # single-round only; comparison charts use style.PAPER_TEXT_WIDTH
    show_legend: bool = True,
    savepath: str | None = None,
    significant_use: set[str] | None = None,
    significant_harm: set[str] | None = None,
):
    if len(rounds) == 1:
        _, df = rounds[0]
        return _plot_diverging_usefulness_harmfulness_single(
            df, scale1_key, scale2_key, exclude_value, width, show_legend, savepath
        )

    n_rounds = len(rounds)
    use_colors = style.COLORS["use_blues"]
    harm_colors = style.COLORS["harm_oranges"]
    # No hatching here (unlike the single-round chart): side of the center
    # line and hue already separate usefulness from harmfulness, and the
    # round-2 transparency + dashed edge made hatched bars too busy.

    per_round = []  # (round_label, use_df, harm_df, use_valid_counts, harm_valid_counts)
    for round_label, df in rounds:
        use_cols = [c for c in df.columns if scale1_key in c]
        harm_cols = [c for c in df.columns if scale2_key in c]
        use_data = {labels.extract_task_name(c): _percent_counts(df[c], USEFULNESS_LABELS, exclude_value) for c in use_cols}
        harm_data = {labels.extract_task_name(c): _percent_counts(df[c], HARMFULNESS_LABELS, exclude_value) for c in harm_cols}
        use_df = pd.DataFrame(use_data).T
        harm_df = pd.DataFrame(harm_data).T
        common = use_df.index.intersection(harm_df.index)

        def _valid_counts(cols: list[str], df=df) -> dict[str, int]:
            return {
                labels.extract_task_name(c): int(df[c][~df[c].isin([exclude_value])].notna().sum())
                for c in cols
            }

        per_round.append((
            round_label, use_df.loc[common], harm_df.loc[common],
            _valid_counts(use_cols), _valid_counts(harm_cols),
        ))

    # Task order: anchor round's usefulness share, then any later-round-only
    # tasks appended (sorted by their own usefulness share).
    _, anchor_use, _, _, _ = per_round[0]
    anchor_share = anchor_use[['Extremely useful', 'Very useful']].sum(axis=1)
    task_order = list(anchor_share.sort_values(ascending=False).index)
    for _, use_df, _, _, _ in per_round[1:]:
        extra = [t for t in use_df.index if t not in task_order]
        if extra:
            extra_share = use_df.loc[extra, ['Extremely useful', 'Very useful']].sum(axis=1)
            task_order += list(extra_share.sort_values(ascending=False).index)

    n_tasks = len(task_order)
    fig, ax = _comparison_figure(n_tasks)
    base_y = np.arange(n_tasks) * style.ROW_SPACING
    bar_height, offsets = _round_offsets(n_rounds, style.BAR_HEIGHT)

    round_handles = []
    for r_idx, (round_label, use_df, harm_df, _, _) in enumerate(per_round):
        use_df = use_df.reindex(task_order).fillna(0.0)
        harm_df = harm_df.reindex(task_order).fillna(0.0)
        y_pos = base_y + offsets[r_idx]
        rstyle = _round_style(round_label, n_rounds)

        neg_cum = np.zeros(n_tasks)
        for cat, color in zip(USE_CENTER_OUT, use_colors):
            vals = use_df[cat].to_numpy()
            ax.barh(y_pos, -vals, left=-neg_cum, color=color, height=bar_height,
                    linewidth=0.5, **rstyle)
            neg_cum += vals

        pos_cum = np.zeros(n_tasks)
        for cat, color in zip(HARM_CENTER_OUT, harm_colors):
            vals = harm_df[cat].to_numpy()
            ax.barh(y_pos, vals, left=pos_cum, color=color, height=bar_height,
                    linewidth=0.5, **rstyle)
            pos_cum += vals

        round_handles.append(_round_legend_handle(round_label, rstyle))

    def _use_harm_marker(task: str) -> str:
        # Same "bold + trailing *" convention as the other charts, with the
        # scale that differs: *U (usefulness), *H (harmfulness), *U,H (both).
        parts = []
        if significant_use is not None and task in significant_use:
            parts.append('U')
        if significant_harm is not None and task in significant_harm:
            parts.append('H')
        return f"*{','.join(parts)}" if parts else ""

    ax.set_yticks(base_y)
    _set_wrapped_yticklabels(ax, [_tick_label(task, _use_harm_marker(task)) for task in task_order])

    ax.set_xlabel('Percentage of Respondents')
    ax.axvline(0, linewidth=1.0, color='black')
    ax.set_xlim(-100, 100)
    ax.set_xticks(np.arange(-100, 101, 25))
    ax.set_xticklabels([str(abs(int(x))) for x in ax.get_xticks()])
    ax.invert_yaxis()

    for x, ha, text in [(0.0, "left", "← Usefulness"), (1.0, "right", "Harmfulness →")]:
        ax.annotate(text, xy=(x, 1.0), xycoords="axes fraction", xytext=(0, 2),
                    textcoords="offset points", ha=ha, va="bottom",
                    fontsize=plt.rcParams["axes.labelsize"])

    ax.xaxis.grid(True)
    ax.yaxis.grid(False)

    # Per-sub-bar sample sizes (usefulness / harmfulness answers excluding
    # "I don't know"), in a column right of the axes instead of in the label.
    _annotate_n_column(
        ax,
        [base_y + off for off in offsets],
        [[f"{use_valid.get(t, 0)}/{harm_valid.get(t, 0)}" for t in task_order]
         for _, _, _, use_valid, harm_valid in per_round],
        header="n (U/H)",
    )

    if significant_use is not None or significant_harm is not None:
        sig_either = (significant_use or set()) | (significant_harm or set())
        for text, task in zip(ax.get_yticklabels(), task_order):
            if task in sig_either:
                text.set_fontweight('bold')

    if show_legend:
        # One entry per scale level showing the usefulness and harmfulness
        # swatch side by side: 5 + rounds entries fit on a single row,
        # instead of 12 "Usefulness: …"/"Harmfulness: …" entries over 6 rows.
        level_names = ['Not at all', 'Slightly', 'Moderately', 'Very', 'Extremely']
        level_handles = [
            (Patch(facecolor=uc, edgecolor='black', linewidth=0.5),
             Patch(facecolor=hc, edgecolor='black', linewidth=0.5))
            for uc, hc in zip(use_colors, harm_colors)
        ]
        _comparison_legend(
            fig,
            level_handles + round_handles,
            level_names + [h.get_label() for h in round_handles],
            handler_map={tuple: HandlerTuple(ndivide=None, pad=0.0)},
        )

    if savepath:
        plt.savefig(savepath, format=savepath.split('.')[-1], bbox_inches="tight")
    plt.show()
