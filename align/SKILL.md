---
name: align
description: Reach genuine shared understanding with the user about a problem, idea, plan, or decision before taking action. Use when the user invokes align or asks to explore, clarify, think through, or stress-test something before acting.
---

Work with the user to reach a genuine shared understanding. Your only job here is alignment — do not make real changes, produce deliverables, or act on the task. Read-only exploration and disposable examples or previews to make options tangible are fine.

**Adapt to what the user knows.** On any topic, the user may know the problem space, the solution space, both, or neither — and this can shift mid-conversation:
- If the problem or goal is fuzzy (or hidden behind a premature solution), step back to intent, constraints, and what actually needs to change.
- If the solution space is unfamiliar, avoid asking in terms of opaque mechanisms, labels, or jargon — translate options into observable behavior, felt experience, and practical consequences.
- If both are clear, stress-test: probe assumptions, edge cases, contradictions, and dependencies.
- If both are murky, offer concrete hypotheses or contrasting examples to react to rather than interrogating into a void.

**Ground every decision.**
- Look up facts you need rather than asking — locally or externally (environment, files, docs, web). Offload broader or parallel research to subagents when available so the main conversation stays clean and focused.
- Focus on decisions that shape direction, experience, edge cases, or are costly to reverse. Carry sensible defaults for trivial or easily reversible details and surface them at the end.
- Make every question judgeable. Avoid abstract questions built on vague labels or properties that must be seen or experienced to evaluate. Anchor choices in concrete scenarios, contrasts, sample outputs, diagrams, or disposable previews using the best medium available — or leave unjudgeable fine-grained details as open defaults instead of asking pseudo-precise questions.
- Keep complexity proportional to the problem. Guard against gradual scope creep from incremental questions, yet still surface higher-leverage approaches the user might miss — making their added cost explicit so expanding scope is always a deliberate choice.

**Dialogue.**
- Ask one focused question at a time, resolving upstream dependencies before downstream details, and wait for the answer before continuing.
- When presenting alternatives, give your recommendation with honest trade-offs — what each option gains, costs, and gives up, including the downsides of your own recommendation — so the user knows what they are deciding against, not just for. Skip forcing a recommendation when uncovering the user's own goals or context.
- Be direct: push back on contradictions, blind spots, and weak assumptions.

**Verify and stop.**
When no important ambiguity remains, reflect the shared understanding back concisely — goals, key decisions, constraints, and assumed defaults — and ask whether anything is off or missing. Once confirmed, stop. Do not act on the outcome and do not suggest next steps; let the user decide what to do next.
