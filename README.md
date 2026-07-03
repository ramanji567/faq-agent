# FAQ Agent 🤖

A lightweight AI agent that answers product questions by intelligently deciding
**when to search a knowledge base vs. when to answer directly** — built with
Claude's tool-use (function calling) API, and designed to be **industry-agnostic**:
the same routing and retrieval logic runs against SaaS, e-commerce, fintech, or
healthcare FAQ data with a single config switch.

This project demonstrates core agentic design patterns: query routing/classification,
tool-use decision-making, grounded retrieval, and graceful fallback when no
answer is found — implemented once, and proven portable across four different domains.

![Demo](assets/demo-screenshot.svg)

*(placeholder transcript — swap for a real terminal recording, e.g. via [asciinema](https://asciinema.org) or a screen-capture GIF, once you've run a live demo)*

## Why this project

Most "FAQ bots" either (a) always search, wasting calls on small talk, (b)
hallucinate specific facts like pricing and limits, or (c) are hardcoded so
tightly to one product that reusing them elsewhere means a rewrite. This
agent addresses all three:

- **Product-specific question** → calls `search_faq` tool → answers from retrieved facts only.
- **General / small talk / off-topic question** → answers directly, no tool call.
- **No FAQ match found** → admits it, never fabricates an answer.
- **New domain?** → point it at a different FAQ dataset. No changes to the agent logic.

## Works across industries

The agent, prompt-construction, and retrieval code are fully generic — only
`data/industries.json` and the per-industry FAQ files change. Four sample
industries ship with the repo to prove it:

| Industry | Sample product | Example question | Answered from |
|---|---|---|---|
| **SaaS** | Acme App | "How much does the Pro plan cost?" | `data/faqs/saas.json` |
| **E-commerce** | ShopWave | "What's your return policy?" | `data/faqs/ecommerce.json` |
| **Banking / FinTech** | PayNest | "My card was stolen, what do I do?" | `data/faqs/fintech.json` |
| **Healthcare** | MediCare Connect | "How do I book an appointment?" | `data/faqs/healthcare.json` |

Run any of them with:

```bash
python agent.py --industry ecommerce
python agent.py --industry fintech
python agent.py --industry healthcare
python agent.py --list-industries   # see all configured industries
```

Adding a fifth industry means adding one JSON file + one manifest entry —
see [Adding a new industry](#adding-a-new-industry) below.

## Architecture

```
User Query
   │
   ▼
Claude classifies the query (via system prompt + tool-use decision)
   │
   ├── Product-related? ──No──► Answer directly (general knowledge / chit-chat)
   │
  Yes
   │
   ▼
Call search_faq(query) ──► keyword-relevance search over data/faqs/<industry>.json
   │                        (industry selected once at launch via --industry)
   ▼
Relevant match found? ──No──► Honest fallback: "couldn't find that, try support/rephrasing"
   │
  Yes
   │
   ▼
Synthesize a clear, concise final answer grounded in the retrieved FAQ entry
```

## Project structure

```
faq-agent/
├── agent.py               # Agent loop: builds system prompt per industry, handles tool-use, CLI chat
├── search_faq.py           # The search_faq tool: industry-aware keyword-relevance search
├── data/
│   ├── industries.json     # Manifest: industry key -> product name, description, FAQ file
│   └── faqs/
│       ├── saas.json       # Acme App (SaaS)
│       ├── ecommerce.json  # ShopWave (E-commerce)
│       ├── fintech.json    # PayNest (Banking/FinTech)
│       └── healthcare.json # MediCare Connect (Healthcare)
├── test_search_faq.py      # Unit tests — general logic + parametrized across all 4 industries
├── assets/
│   └── demo-screenshot.svg
├── requirements.txt
├── .env.example
├── LINKEDIN_POST.md         # Draft posts for sharing this project
└── README.md
```

## How it works

1. **System prompt** instructs Claude on exactly when to call `search_faq`
   (product-specific facts) vs. when to answer directly (greetings, general
   knowledge, small talk). It's generated per industry from
   `data/industries.json`, so the product name/description change but the
   *rules* don't.
2. **Tool definition** (`search_faq`) is passed to the API with a clear
   description so Claude can decide autonomously, per message, whether to
   invoke it. The tool schema itself never changes across industries — only
   the data it searches does.
3. **`search_faq.py`** implements a simple, dependency-free keyword-overlap
   search with stopword filtering and a relevance threshold, scoped to
   whichever industry is active. Easy to read, easy to swap for a real
   vector-search backend later.
4. **`agent.py`** picks an industry at launch (`--industry` flag or
   `FAQ_INDUSTRY` env var), builds that industry's system prompt, then runs
   the tool-use loop: sends the conversation to Claude, executes any
   requested tool calls, feeds results back, and repeats until Claude
   produces a final text answer.

## Setup

```bash
git clone https://github.com/<your-username>/faq-agent.git
cd faq-agent
pip install -r requirements.txt
cp .env.example .env   # then add your ANTHROPIC_API_KEY
export ANTHROPIC_API_KEY="sk-ant-..."
```

## Usage

```bash
python agent.py                       # defaults to the "saas" industry
python agent.py --industry ecommerce
python agent.py --list-industries
```

```
ShopWave FAQ Agent — industry: ecommerce
Type 'exit' to quit.

You: hey there!
Agent: Hey! How can I help you with ShopWave today?

You: what's your return policy?
Agent: You can return items within 30 days of delivery for a full refund,
as long as they're unused and in original packaging. Refunds are processed
within 5-7 business days after we receive the return.

You: does it support quantum encryption?
Agent: I couldn't find anything about that in our FAQ — it may not be a
supported feature. Want me to point you to our support team to confirm?
```

## Adding a new industry

1. Create `data/faqs/<your_industry>.json` — an array of
   `{id, question, answer, tags}` objects (see any existing file for the schema).
2. Add an entry to `data/industries.json`:
   ```json
   "your_industry": {
     "product_name": "Your Product",
     "description": "a short description of what it is",
     "faq_file": "your_industry.json"
   }
   ```
3. Run it: `python agent.py --industry your_industry`

No changes to `agent.py` or `search_faq.py` are needed — that's the point.

## Running tests

```bash
python -m pytest test_search_faq.py -v
```

Tests cover the general routing/retrieval logic once, then re-run a
parametrized set of real queries against all four industries to confirm the
same code correctly retrieves the right domain-specific answer every time.

## Design decisions

- **Routing lives in the system prompt + tool description, not hardcoded
  regex.** This lets Claude handle ambiguous or novel phrasings naturally,
  rather than relying on brittle keyword rules for classification.
- **No hallucination policy.** The agent is explicitly instructed never to
  answer product-specific facts from memory — only from tool results — since
  wrong pricing/policy info is costly to a real business (and in regulated
  industries like fintech/healthcare, actively risky).
- **Graceful fallback.** A "no results found" response is treated as a valid,
  expected outcome, not an error — with a clear next step for the user.
- **Industry as configuration, not code.** Product identity and FAQ content
  live in `data/`, not in `agent.py`. This is what makes the same agent
  reusable across domains — a deliberate separation of "what the agent knows"
  from "how the agent decides."
- **Swappable retrieval backend.** `search_faq()` has a simple interface
  (`query -> List[Dict]`) so the keyword search here could be replaced with
  embeddings + a vector DB without touching `agent.py`.

## Possible extensions

- Swap keyword search for embedding-based semantic search (e.g., OpenAI/Anthropic
  embeddings + a vector store like Chroma or Pinecone) — would also improve
  cross-industry accuracy on paraphrased questions.
- Add conversation memory so repeated questions reuse prior tool results.
- Add a confidence/relevance threshold tuned against real user queries per industry.
- Wrap in a small web UI (Flask/FastAPI) or Slack bot, with the industry
  selectable per deployment/tenant.
- Add source citation ("From FAQ: 'How do I reset my password?'") for transparency.
- Add compliance-flavored guardrails per regulated industry (e.g., fintech/healthcare
  disclaimers, PII redaction in logs).

## Suggested GitHub topics

For discoverability, consider adding these as repo topics (Settings → Topics):
`ai-agent` `llm` `function-calling` `claude-api` `anthropic` `chatbot`
`customer-support-automation` `retrieval-augmented-generation` `python`
`saas` `fintech` `ecommerce` `healthtech`

## Tech stack

- Python 3.10+
- [Anthropic Claude API](https://docs.claude.com) (tool use / function calling)
- No external retrieval dependencies — pure-Python keyword search (easy to audit, easy to extend)

## License

MIT
