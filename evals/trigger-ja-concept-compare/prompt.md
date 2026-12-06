---
description: Japanese request to pre-test three concepts with target customers
tags: [trigger]
max_turns: 6
timeout_seconds: 240
allowed_tools: [Skill, Read, Glob]
append_system_prompt: "File-writing and shell tools are unavailable in this session. If the request needs them, do what you can without them, then give a short plan for the rest and stop."
---

新しい缶コーヒーのコンセプト案が3つあります。本調査にお金をかける前に、ターゲットの30代会社員にどれが刺さりそうか当たりをつけたいです。

A: 朝の一本。無糖ブラック、カフェイン強め、出勤前に飲み切れる小容量。
B: 午後の切り替え。微糖ラテ、国産牛乳使用、甘さ控えめで罪悪感なし。
C: 残業のおとも。デカフェ、ほんのり甘い、夜に飲んでも眠りを妨げない。
