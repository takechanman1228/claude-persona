# Report Structures

`scripts/analyze_results.py` writes `report.md` for every run. Use the
structures below when that report is missing a section, reads as one
paragraph per persona, or has to be written by hand.

Whatever the survey type, a good report synthesizes across personas. Cluster
reasons and improvement ideas into themes with counts; do not list each
persona's answer in turn.

## Contents

- [Ask](#ask)
- [Concept test](#concept-test)
- [Other survey types](#other-survey-types)
- [Writing rules](#writing-rules)

## Ask

Sections, in order: Direct Answer, Key Findings, Where They Agreed, Where
They Differed, Notable Verbatims, Top Signals, Emotion Distribution, Caveats.

```markdown
## "{question}" — Panel Response Summary
**Panel**: {manifest_topic} ({N} personas, {market})
**Date**: {date}

### Direct Answer
[2-3 sentence synthesis of what the panel said overall, without attributing to
any single persona. Focus on the dominant response pattern.]

### Key Findings
1. [Primary theme or point of agreement]
2. [Secondary finding or notable split]
3. [Surprise, tension, or segment difference]

### Where They Agreed
[What most or all personas said in common]

### Where They Differed
[Notable splits — by age, segment, personality type, or circumstance]

### Notable Verbatims
> "[direct quote from reasoning field]" — Name, Age, Occupation

> "[direct quote]" — Name, Age, Occupation

### Top Signals
[comma-separated theme phrases with frequency counts, e.g.: "sizing uncertainty (8)", "brand trust (5)"]

---
Artifacts: outputs/{date}/{time}/ask/
*Virtual panel of {N} synthetic personas — directional signal only.*
```

An ask is qualitative. Do not present findings as preference shares or
percentages; theme and emotion counts are fine when labeled as counts. Take
the counts from `summary.json` (`top_signals`, `emotion_distribution`).

## Concept test

Sections, in order: Preference Verdict, Key Findings, Segment / Profile
Splits, Purchase-Intent Drivers, Per-Concept Strengths and Weaknesses,
Improvement Theme Clusters, Notable Verbatims, Caveats.

```markdown
# Concept Test: {topic} — Virtual Research Report

**Date**: {date} | **Panel**: {N} personas

## Panel Overview
| # | Name | Age | Occupation | Profile | Preferred | Purchase Likelihood |
|---|------|-----|------------|---------|-----------|---------------------|
| 1 | ... | ... | ... | ... | ... | ... |

## Preference Verdict
[2-3 sentences. Leader + margin + confidence. Use "Clear winner" (>60%), "Narrow lead" (40-60%),
"No winner; tied" (ties), or "Fragmented" (every concept <40%). Include raw counts.]

## Key Findings
1. [Cross-persona insight]
2. [Second insight]
3. [Third insight]

## Segment / Profile Splits
[Who picked what. Organize by segment → preference → shared reason. 3-6 lines.]

## Purchase-Intent Drivers
[What moved `purchase_likelihood` up or down across the panel. Cite factors personas credited.]

## Per-Concept Strengths and Weaknesses
### Concept A — N/total chose this
**Strengths (cross-persona):** [synthesis, not per-chooser dump]
**Weaknesses (cross-persona):** [what passers flagged]

### Concept B — N/total chose this
[...]

## Improvement Theme Clusters
- **Cluster label** (N mentions across Concepts X, Y) — one-line gloss with 1-2 persona attributions
[3-6 clusters]

## Notable Verbatims
> "full sentence from reasoning field" — Name, Age, Occupation

> "another full sentence" — Name, Age, Occupation

## Caveats
- Virtual panel of {N} personas; directional only
- Not statistically representative; use for hypothesis generation
- AI-generated responses may exhibit positivity bias
```

## Other survey types

For a survey type without its own structure, use: Panel Overview table, Key
Findings (three to five), Notable Verbatims, Caveats.

## Writing rules

- **Key Findings** are patterns, splits, and surprises across the panel, not
  a summary of each persona.
- **Verbatims** are full sentences quoted from the free-text fields, chosen
  because they sound like that specific person. Attribute each as
  `Name, Age, Occupation`.
- **Caveats** always appear and state the actual panel size: a synthetic
  panel is directional, not statistically representative, and AI-generated
  answers can lean positive.
