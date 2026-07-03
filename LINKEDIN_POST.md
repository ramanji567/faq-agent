# LinkedIn Post Draft

Pick whichever version fits your voice — or mix and match.

---

## Option A — leads with adaptability (recommended, matches current repo framing)

🤖 Built an AI agent this week, then asked myself: would this only work for
one product, or does the *pattern* actually generalize?

So I built a FAQ Agent using Claude's tool-use API — one that decides for
itself when it needs to search a knowledge base vs. when it can just answer —
and then proved the design by pointing the exact same code at four different
industries:

✅ SaaS (Acme App) — "How much does the Pro plan cost?"
✅ E-commerce (ShopWave) — "What's your return policy?"
✅ Banking/FinTech (PayNest) — "My card was stolen, what do I do?"
✅ Healthcare (MediCare Connect) — "How do I book an appointment?"

Same routing logic, same retrieval code, same "never fabricate an answer"
policy — only a config file changes per industry. Adding a 5th industry is
one JSON file, zero code changes.

The interesting part isn't really the FAQ bot — it's the separation between
*how the agent decides* (generic) and *what the agent knows* (swappable
config). That's the part that transfers to real work.

Code + writeup on GitHub: [link]

#AI #LLM #SoftwareEngineering #Claude #BuildInPublic

---

## Option B — short & punchy

🤖 Built a small AI agent this week and wanted to share how it thinks, not just what it does.

Most "FAQ bots" fall into one of two traps: they search the knowledge base for
every message (even "hi there!"), or they confidently make up answers when
nothing relevant exists.

So I built a FAQ Agent using Claude's tool-use API that does neither:
✅ Classifies whether a question actually needs product-specific facts
✅ Only calls the search tool when it's needed
✅ Never fabricates an answer — if the FAQ doesn't have it, it says so
✅ Synthesizes retrieved info into a clear, human answer instead of dumping raw text

As a stress test, I pointed the same agent at four different industries
(SaaS, e-commerce, fintech, healthcare) — same code, different config. It held up.

Code + writeup on GitHub: [link]

#AI #LLM #SoftwareEngineering #Claude #BuildInPublic

---

## Option C — more technical / detailed

I've been exploring agentic design patterns and built a small FAQ Agent to
demonstrate one of the most important (and most overlooked) parts of building
with LLMs: **knowing when *not* to call a tool.**

The agent:
→ Routes each incoming question — product-specific facts go through a
  `search_faq` retrieval tool; small talk and general questions get answered
  directly, with zero wasted tool calls
→ Never answers pricing/policy/feature questions from model memory —
  everything specific to the product is grounded in retrieved FAQ content
→ Handles the "no answer found" case gracefully instead of hallucinating
→ Uses Claude's tool-use (function calling) API to make the routing decision
  autonomously, rather than hardcoding brittle keyword rules

To validate the design was actually generic (not just tuned to one demo), I
configured it for 4 industries — SaaS, e-commerce, fintech, and healthcare —
via a single JSON manifest, with zero changes to the agent or retrieval code.

It's intentionally small (~250 lines, no external retrieval dependencies) so
the core agent logic is easy to read end-to-end.

Repo (with architecture diagram + design notes in the README): [link]

Would love feedback from anyone building similar agent workflows.

#AI #MachineLearning #Agents #Python #ClaudeAPI

---

## Option D — hiring-focused framing

Sharing a project from my portfolio: a **FAQ Agent** built to show core
agentic AI patterns end-to-end — query routing, tool-use decision-making,
grounded retrieval, and graceful failure handling — then validated across
four industries (SaaS, e-commerce, fintech, healthcare) to prove the design
generalizes rather than just working for one demo.

What I focused on:
• Clean separation between the routing/decision layer, the retrieval layer,
  and the domain data (so the agent is reusable, not one-off)
• A "no hallucination" policy — the agent only states facts it retrieved
• Test coverage for the retrieval logic, parametrized across all 4 industries
• A README written like documentation I'd want to hand off to a teammate

Open to feedback, and happy to walk through the design decisions with anyone
who's curious. Repo: [link]

#OpenToWork #AIEngineering #Python #Portfolio

---

### Notes before posting
- Replace `[link]` with your GitHub repo URL.
- Swap `assets/demo-screenshot.svg` in the repo for a real terminal recording
  (e.g. record with `asciinema rec demo.cast`, convert to GIF with
  `agg demo.cast demo.gif`, then embed the GIF in the README instead) —
  consider recording 2-3 short clips across different `--industry` values to
  show the adaptability live.
- Tag Anthropic / #ClaudeAPI if you want extra visibility from that community.
