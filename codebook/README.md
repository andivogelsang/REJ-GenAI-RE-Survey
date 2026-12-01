# Qualitative codebook

Thematic coding of the open-text questions on positive and negative
experiences with GenAI per RE activity (RQ3).

## Round 1

`round1/coding-benefits-drawbacks_V1.xlsx` — the coding schema used for
round 1 (14 themes / 52 codes). Sheets:

- `codebook` — the code list with per-RE-activity frequency counts.
- `elicitation`, `analysis`, `specification`, `validation`, `management` —
  one sheet per RE activity with the answer excerpts assigned to each code,
  tagged with their Response ID.

Copied from the round-1 package (10.5281/zenodo.18207273).

## Round 2

Two coders coded the round-2 free-text answers with the round-1 codebook as
the starting point, mapping each answer to an existing or a new code. Two
further reviewers checked the result. Benefits and drawbacks are in separate
files:

- `round2/Round 2-coding-benefits-V1.xlsx` — benefits (6 themes).
- `round2/Round 2-coding-drawbacks_V1.xlsx` — drawbacks (9 themes).

Each file has the same structure:

- `codebook` — the code list (Theme | Code) with per-RE-activity frequency
  counts (columns `Eli`, `Ana`, `Spe`, `Val`, `Man`).
- `BENEFITS_<activity>` / `DRAWBACKS_<activity>` — one sheet per RE activity
  (elicitation, analysis, specification, validation, management). The sheet
  is organized as a hierarchy of theme > code > sub-code. Below each code are
  the answer excerpts assigned to it, each tagged with the respondent's
  Response ID (e.g., `[88] Creates a summary of stakeholder requests`). The
  IDs refer to the round-2 raw data in `data/round2/`. Some cells contain
  short notes from the coders on how an answer was interpreted.

## Answers that were not coded

In both rounds, each activity sheet ends with two groups of answers that did
not receive a code:

- `NOT PROCESSED` — answers that do not describe a benefit or drawback of
  GenAI for the activity (e.g., statements about the survey or about another
  activity).
- `GENERIC` — answers too unspecific to assign a code (e.g., "It helps with
  my daily tasks").
