# Day {{N}}: {{Lesson Title}}

> **Module {{M}} — {{Module Name}}** · Lesson {{N}} of 60
> _{{One-line hook — the promise of this lesson in plain language}}_

<!-- SUBSTACK SETTINGS
Subtitle: {{the hook again, ~10 words}}
Access: {{Free for Days 1–10 / Paid from Day 11}}
Repo branch/tag: day-{{NN}}
Estimated read: {{X}} min · Estimated build: {{Y}} min
-->

---

## Where we are

{{2–3 sentences. What we built last time, what hurts now, and the single question
this lesson answers. Always connect to the running system — never start cold.}}

**By the end of today you'll be able to:**
- {{concrete capability 1}}
- {{concrete capability 2}}
- {{concrete capability 3}}

---

## The concept

{{The conceptual deep dive. Lead with the *why*, then the *what*. Use a concrete
scenario from the job-queue domain, not abstract theory. If there's a mental model
that unlocks the topic, state it in one bold sentence early.}}

{{Diagram goes here whenever structure, flow, or state is involved — see the
diagram block below. A lesson about anything that moves through the system should
show that movement.}}

```mermaid
%% Replace with the lesson's diagram. Keep it focused on ONE idea.
flowchart LR
    A[Producer] -->|enqueue| B[(Broker)]
    B -->|dequeue| C[Worker]
```

---

## The code

{{Practical, runnable Python/FastAPI. Rules:
- Every snippet must run as shown OR clearly mark `# ... unchanged` elisions.
- Type hints always. async-native where it fits the stack.
- Show the smallest diff that teaches the point, not the whole file.
- The full version lives in the repo at `day-{{NN}}`; link it.}}

```python
# {{filename.py}} — the part that matters today
from __future__ import annotations

# ... your focused snippet here
```

> 📦 **Full runnable code:** `github.com/{{user}}/{{repo}}` → tag `day-{{NN}}`
> Clone, `git checkout day-{{NN}}`, follow the README to run it.

---

## 🏛️ Think Like an Architect

{{The trade-off discussion. This is the section senior readers come for. Pick ONE
real decision this lesson forces and argue both sides honestly. Name the failure
mode of each choice. End with "here's what I'd actually do and why" — a real
opinion, not a fence-sit.}}

| Option | Wins when… | Pays the cost in… |
|---|---|---|
| {{A}} | {{condition}} | {{tradeoff}} |
| {{B}} | {{condition}} | {{tradeoff}} |

---

## 🚀 Production Ready

{{One tip that separates a toy from something you'd run on call. A config, a metric
to watch, a foot-gun that bites at 2 a.m., or a "you forgot to handle X" catch.
Keep it to 2–4 sentences and make it specific.}}

---

## 🔨 Daily Coding Constraint

{{The thing to build or break today. State it as a checkable task, not a vibe.}}

**Build:**
> {{The precise deliverable. "Make X do Y and prove it with Z."}}

**Prove it works:**
- [ ] {{observable success criterion 1}}
- [ ] {{observable success criterion 2}}

**Stretch (optional):**
> {{a harder variant for readers who want more}}

---

## Tomorrow

{{One-sentence teaser that creates a small open loop. Name the problem Day {{N+1}}
solves so readers feel the pull to continue.}}

---

_New lesson daily. {{Free through Day 10 — then paid.}} If this helped, subscribe and
share with someone who's ever copy-pasted a Celery config without knowing why it works._
