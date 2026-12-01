# GenAI in Requirements Engineering: Two-Round Practitioner Survey

Replication package for the journal article *"From Whether to How: A
Replication Study on GenAI in Requirements Engineering Practice"*. The article
replicates a practitioner survey on the use of generative AI (GenAI) in
requirements engineering (RE) and compares the two rounds:

- **Round 1** — data collected Nov 2024–Mar 2025, originally reported in
  *"Opportunities and Limitations of GenAI in RE: Viewpoints from Practice"*
  (REFSQ 2026, doi:10.1007/978-3-032-21423-2_22). The round-1 data and
  codebook in this package are copies of the round-1 replication package:
  [10.5281/zenodo.18207273](https://doi.org/10.5281/zenodo.18207273).
- **Round 2** — data collected May 26–Aug 27, 2026, with the same
  questionnaire plus two added questions.

<!-- NONANON-START -->
The survey was run in collaboration with the IREB Special Interest Group on
AI & RE (SIG #AIREB). See `CITATION.cff` for how to cite this package.
<!-- NONANON-END -->

## Contents

```
data/
├── README.md                 file-by-file description of the survey data
├── round1/                   raw export, questionnaire, round-1 supplements
│   └── free-form/            free-text answers, one Markdown file per question
└── round2/                   raw export, questionnaire, inclusion flags
    └── free-form/            free-text answers, one Markdown file per question
codebook/
├── README.md                 structure of the coding spreadsheets
├── round1/                   thematic coding of round 1 (14 themes / 52 codes)
└── round2/                   thematic coding of round 2 (benefits and drawbacks)
src/genai_re_survey/          loading, schema alignment, statistics, plotting
notebooks/                    01_round1_analysis, 02_round2_analysis, 03_comparison
figures/
├── round1/, round2/          per-round figures
└── comparison/               round-1 vs. round-2 figures and significance_tests.csv
```

The figures in the article are the files in `figures/comparison/` with the
same names. The test statistics reported in the article are in
`figures/comparison/significance_tests.csv` (see below).

## Data protection

Both surveys were anonymous and asked for no personal data. One round-2
respondent wrote an email address into the closing free-text question; we
replaced it with `[email removed]` in every file. Apart from this, the
response data is published as exported from LimeSurvey.

## Data screening

`src/genai_re_survey/loading.py` applies three exclusion criteria before any
analysis (see the module docstring and the article's Data Screening section):

1. Drop records without any answer (LimeSurvey creates a record as soon as
   someone opens the survey link).
2. Drop respondents who answered only background questions and no question
   on RQ1–RQ4.
3. Drop respondents who are affiliated with a university or research
   organization *and* have no or less than two years of RE experience.

| | Raw records | After 1 | After 2 | After 3 (analyzed) |
|---|---|---|---|---|
| Round 1 | 150 | 130 | 109 | 109 |
| Round 2 | 102 | 75 | 72 | 66 |

The REFSQ 2026 paper analyzed all 130 round-1 respondents who provided any
data. Because this package applies the same screening to both rounds,
round-1 numbers that depend on the sample size can differ from that paper.

`schema.py` documents how the column names of the two exports differ (a few
reworded questions, three typo fixes, and LimeSurvey's per-question timing
columns in round 2) and how `loading.py` maps both to a shared vocabulary.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python >= 3.10 (verified with
3.14). `uv.lock` pins the exact versions used.

```bash
uv venv .venv
uv pip install --python .venv -e ".[notebooks]"
```

## Reproducing the results

Run the three notebooks in `notebooks/` in order. Each notebook only loads
the data and calls `genai_re_survey.reports`. To run them without opening
Jupyter:

```bash
MPLBACKEND=Agg .venv/bin/python -m nbconvert --to notebook --execute --inplace notebooks/0*.ipynb
```

- `01_round1_analysis.ipynb` — round-1 figures and percentages
  (`figures/round1/`).
- `02_round2_analysis.ipynb` — the same analysis for round 2
  (`figures/round2/`).
- `03_comparison.ipynb` — round-1 vs. round-2 figures, significance tests,
  and a schema diff listing questions that exist in only one round
  (`figures/comparison/`).

Re-running the notebooks on this package reproduces all figures and
`significance_tests.csv` exactly.

### Significance tests

`03_comparison.ipynb` tests every family of paired items for a difference
between the rounds (`src/genai_re_survey/stats.py` documents the method):

- Fisher's exact test for Yes/No and multi-select items, with the odds ratio
  as effect size.
- Mann-Whitney U test for ordinal items (5-point usefulness and harmfulness
  ratings, frequency of GenAI use, experience levels), with the
  rank-biserial correlation as effect size. "I don't know" answers, and
  free-text "Other" answers on the frequency question, are excluded.
- Benjamini-Hochberg false discovery rate correction within each family of
  related items (e.g., all prevention reasons), not across all tests.

Items with q < 0.05 are marked with `*` on the comparison figures.
`figures/comparison/significance_tests.csv` contains one row per test (169
tests in 15 families):

| Column | Meaning |
|---|---|
| `family` | group of related items; the FDR correction is applied within it |
| `item` | answer option or rated task; ratings end in "(Usefulness)" or "(Harmfulness)" |
| `n1`, `n2` | number of respondents in round 1 / round 2 who answered the item ("I don't know" and "Other" excluded for ordinal items) |
| `count1`, `count2` | number of respondents who selected the option (Fisher tests only) |
| `pct1`, `pct2` | `count` as a percentage of `n` (Fisher tests only) |
| `effect_size` | odds ratio (round 1 vs. round 2; < 1 means the share is higher in round 2) or rank-biserial r (> 0 means higher ratings in round 2) |
| `effect_label` | `odds_ratio` or `rank_biserial_r` |
| `p` | two-sided p-value |
| `q` | Benjamini-Hochberg adjusted p-value within the family |
| `significant` | `True` if q < 0.05 |

### Free-text answers

`genai_re_survey.reports.export_freetext_responses(df, round_name, outdir)`
writes the files in `data/round{1,2}/free-form/`: every "Other" write-in and
every comment field, one Markdown file per question, each answer tagged with
its Response ID. The qualitative coding in `codebook/` refers to the same
Response IDs.

## License

Code (`src/`, `notebooks/`) is licensed under the MIT License (`LICENSE`).
Data (`data/`, `codebook/`) and figures are licensed under CC BY 4.0
(`DATA_LICENSE`), like the round-1 package.
