---
description: Request for a reusable set of synthetic customers
tags: [trigger]
max_turns: 6
timeout_seconds: 240
allowed_tools: [Skill, Read, Glob]
append_system_prompt: "File-writing and shell tools are unavailable in this session. If the request needs them, do what you can without them, then give a short plan for the rest and stop."
---

I need a reusable set of synthetic customers for a stroller brand: US parents with a baby under one. I want about eight of them so I can run questions past them over the next few weeks.
