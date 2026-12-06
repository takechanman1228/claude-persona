---
description: The word persona in a coding task
tags: [no-trigger]
max_turns: 6
timeout_seconds: 240
allowed_tools: [Skill, Read, Glob]
append_system_prompt: "File-writing and shell tools are unavailable in this session. If the request needs them, do what you can without them, then give a short plan for the rest and stop."
---

Add a `persona` field to the User model, a string enum with values admin, editor and viewer, and tell me what the migration should look like.
