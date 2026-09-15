# GenAI in RE: Survey Analysis

Replication package for *"Opportunities and Limitations of GenAI in RE:
Viewpoints from Practice — A Replicated Study"*, a journal extension (round 1
+ round 2 + a round-to-round comparison) of a survey study on Generative AI
usage in Requirements Engineering, run in collaboration with the IREB
Special Interest Group on AI & RE (SIG#AIREB). See `CITATION.cff` for the
current citation; it will be updated with venue/DOI once the journal article
is accepted.

- **Round 1** — data collection Nov 2024–Mar 2025. Originally reported on
  its own in *"Opportunities and Limitations of GenAI in RE: Viewpoints from
  Practice"* (REFSQ 2026); that conference paper is now prior work this
  journal extension builds on, not the primary citation for this repository
  (see `CITATION.cff`). Dataset archived at Zenodo:
  [10.5281/zenodo.18207273](https://doi.org/10.5281/zenodo.18207273)
  (CC-BY-4.0).
- **Round 2** — a second wave of responses collected for the journal
  extension.

The survey was anonymous and collected no personal data (see the Construct
Validity discussion in the round-1 paper); the response data is published
as-is.

## Layout

```
data/
├── round1/          raw export + questionnaire + supplementary materials
│   └── free-form/   per-question exports of "Other"/comment free-text responses
└── round2/          raw export
    └── free-form/   per-question exports of "Other"/comment free-text responses
codebook/
└── round1/          qualitative coding schema (14 themes / 52 codes)
src/genai_re_survey/ shared loading, schema-alignment, plotting, and report code
notebooks/           01_round1_analysis / 02_round2_analysis / 03_comparison
figures/             generated PDFs, one subfolder per notebook
```

`src/genai_re_survey/schema.py` documents exactly how round 1 and round 2
column names differ (a handful of reworded questions, three typo fixes, and
LimeSurvey's per-question timing metadata in round 2) and how `loading.py`
normalizes both to a shared vocabulary before any analysis code sees them.

`loading.py`'s module docstring documents the three response-level filters
applied before any analysis (dropping fully-empty ghost responses, dropping
respondents who only answered demographic questions, and dropping
respondents with a purely academic background who are also early-career in
RE) and the resulting sample sizes: round 1 150→130→109 raw→final
respondents (unaffected by the third filter), round 2 102→75→72→66.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python >= 3.10 (developed and
verified against 3.14).

```bash
uv venv .venv
uv pip install --python .venv -e ".[notebooks]"
```

## Reproducing the figures

Run the three notebooks in `notebooks/`, in order — each is a thin wrapper
around `genai_re_survey.reports`:

- `01_round1_analysis.ipynb` reproduces round 1's RQ1-RQ4 figures and
  underlying percentages from the REFSQ 2026 paper (`figures/round1/`).
  Demographic figures/percentages do not match that paper exactly: they were
  computed there on all 130 round-1 respondents who provided any data,
  whereas this repository's demographic-only-response and academic/
  early-career filters (see above) now also apply to round 1, leaving
  n=109 — see `CITATION.cff`'s notes and the journal paper's Section 4.1
  footnote for the reconciliation. RQ1-RQ4 percentages are unaffected since
  none of round 1's excluded respondents answered any RQ1-RQ4 question.
  Figures also no longer carry an in-image title (the paper's caption
  provides it instead), so they aren't byte-identical to the versions
  embedded in the published PDF even where the underlying data matches.
- `02_round2_analysis.ipynb` runs the same analysis against round 2
  (`figures/round2/`).
- `03_comparison.ipynb` renders round-1-vs-round-2 paired/grouped figures,
  tests every family of paired items for a significant round-to-round
  difference, and prints a schema diff flagging anything unique to either
  round (`figures/comparison/`).

### Significance testing

`03_comparison.ipynb` also runs round-1-vs-round-2 significance testing via
`genai_re_survey.stats`/`genai_re_survey.reports.compare_round_significance`:
Fisher's exact test for Yes/No items (robust to the small/zero cell counts
common at these sample sizes, unlike chi-square), Mann-Whitney U for ordinal
items (5-point Likert usefulness/harmfulness ratings, experience-level
scales), and Benjamini-Hochberg FDR correction applied *within* each family
of related items (e.g. all prevention reasons together), not once globally.
See `src/genai_re_survey/stats.py`'s module docstring for the full method.

Significant items (q < 0.05) are marked bold with a trailing `*` directly on
the comparison charts; every test's full numbers — n, effect size
(odds ratio or rank-biserial r), p, and q — are written to
`figures/comparison/significance_tests.csv`.

### Free-text export

`genai_re_survey.reports.export_freetext_responses(df, round_name, outdir)`
writes every substantive free-text question (both "Other" write-ins on
closed questions and the separate comment boxes on the usage/training-
interest/skills questions) to one Markdown file per question under
`data/round{1,2}/free-form/`, tagging each response with its Response ID.
The 15 files with enough responses for a genuine theme also carry a short
"AI-generated summary" section appended by hand after generation, and
round 2's `genai_tools_used.md` carries a hand-built tool-mention-frequency
table; re-running `export_freetext_responses` overwrites the whole file and
drops both, so they need to be re-added after any regeneration triggered by
a change to the underlying data.

## Citation

See `CITATION.cff`. Code is MIT-licensed (`LICENSE`); survey data is
CC-BY-4.0 (`DATA_LICENSE`), matching the round-1 Zenodo deposit.
