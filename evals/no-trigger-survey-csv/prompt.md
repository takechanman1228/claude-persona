---
description: Analysis of real survey data
tags: [no-trigger]
max_turns: 6
timeout_seconds: 240
allowed_tools: [Skill, Read, Glob]
append_system_prompt: "File-writing and shell tools are unavailable in this session. If the request needs them, do what you can without them, then give a short plan for the rest and stop."
---

I have a CSV export of last quarter's NPS survey with a segment column. Once I share it, compute the score per segment and tell me which segment moved the most.
