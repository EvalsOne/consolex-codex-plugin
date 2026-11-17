---
name: consolex-schedule
description: Run a ConsoleX task on a schedule in the Codex app without installing the task as a Skill. The scheduled prompt says where to run and which task; the task in ConsoleX defines the work and checks.
---

The ConsoleX UserPromptSubmit hook has looked up the task and added what to do next, with the exact prompts, to context. Follow it: turn the time into an RRULE, then create the scheduled task with the Codex app's automation_update tool (or update the one that already runs this task), passing the prompt exactly as given. Do not install a task Skill to set up the schedule. If several tasks or none were listed, show the list, ask which task, and create nothing.

If no ConsoleX hook result is present, call the ConsoleX consolex_schedule tool with the task part of the arguments (not the time) and this chat's folder, and follow its result the same way. If you have no such tool either, explain that the ConsoleX hooks must be installed and trusted; create nothing.
