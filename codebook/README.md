# Qualitative codebook

Thematic coding of the open-text questions on positive and negative
experiences with GenAI per RE activity (RQ3).

## Round 1

`round1/coding-benefits-drawbacks_V1.xlsx` — the coding schema used for
round 1 (14 themes / 52 codes). Sheets:

- `codebook` — the code list with per-RE-activity frequency counts.
- `elicitation`, `analysis`, `specification`, `validation`, `management` —
  code assignments per participant response, one sheet per RE activity.

Sourced from the round-1 Zenodo deposit (10.5281/zenodo.18207273).

## Round 2

Two authors coded the round-2 free-text answers with the round-1 codebook as
the starting point, mapping each answer to an existing or a new code. The
other two authors reviewed the result. Benefits and drawbacks are in separate
files:

- `round2/Round 2-coding-benefits-V1.xlsx` — benefits (6 themes).
- `round2/Round 2-coding-drawbacks_V1.xlsx` — drawbacks (9 themes).

Each file has the same structure:

- `codebook` — the code list (Theme | Code) with per-RE-activity frequency
  counts (columns `Eli`, `Ana`, `Spe`, `Val`, `Man`).
- `BENEFITS_<activity>` / `DRAWBACKS_<activity>` — one sheet per RE activity
  (elicitation, analysis, specification, validation, management). Each row is
  a code path (theme > code > sub-code) with the IDs of the respondents whose
  answer was assigned that code. Respondent IDs refer to the round-2 raw data
  in `data/round2/`.
