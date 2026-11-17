---
name: consolex-start
description: Do a ConsoleX task in this session without adding it as a Skill. Give words from its name, its UUID or its ConsoleX link, optionally followed by -- and a request for this time.
---

The ConsoleX UserPromptSubmit hook normally handles this command and adds its result to context. If no task activation result is present, call `consolex_start_task` with the named task and the user's additional request, if any. In an unattended run also pass `unattended=true` and the scheduler's Automation ID as `schedule_id`. Continue only when the tool returns `status="started"` for the requested task. Never supply `_activation_context`; the trusted hook fills it. Reading SKILL.md alone does not activate a task. If the tool is missing or startup fails, report that the task was not started and do not execute, synthesize, publish or send anything for it.

Once activated, say briefly which task you are starting, then do it by following the returned task Skill, latest approved method and tools note. Read supporting SKILL.md paths when a step needs them. ConsoleX checks the delivery as for an added task. If several tasks matched, show the candidates and ask which one; in an unattended run report the ambiguity and stop without waiting.
