"""
agent.py

A simple FAQ Agent built on the Anthropic API's tool-use (function calling)
feature. The agent decides on its own, per user message, whether it needs
to call the `search_faq` tool (for product-specific questions) or whether
it can respond directly (for greetings / general / off-topic questions).

Multi-industry: the same routing + retrieval logic works across different
products/domains. Pick one at launch with --industry (or the FAQ_INDUSTRY
env var); run --list-industries to see what's configured.

Usage:
    export ANTHROPIC_API_KEY="sk-ant-..."
    python agent.py                        # defaults to the "saas" industry
    python agent.py --industry ecommerce
    python agent.py --list-industries
"""

import argparse
import json
import os
import sys

try:
    import anthropic
except ImportError:
    anthropic = None  # only required for the actual chat loop, not --list-industries

from search_faq import get_industry_config, list_industries, search_faq

MODEL = "claude-sonnet-4-6"

# Set once in main() based on --industry / FAQ_INDUSTRY, then read by run_tool().
# (Kept as a module-level value rather than threading a parameter through the
# whole tool-use loop, since one running agent process serves one industry.)
CURRENT_INDUSTRY = os.environ.get("FAQ_INDUSTRY", "saas")


def build_system_prompt(product_name: str, description: str) -> str:
    return f"""You are a helpful, friendly support assistant for {product_name},
{description}.

For every user message, first decide whether it relates to {product_name}
(its features, pricing, setup, troubleshooting, account/billing, security,
policies, etc.).

Rules:
- If the question is product-related, call the `search_faq` tool with a
  short, keyword-style search query BEFORE answering. Do not rely on your
  own memory for product-specific facts (pricing, limits, policies, steps)
  since only the FAQ database is authoritative.
- If the question is general conversation, small talk, a greeting, or
  clearly unrelated to the product, answer directly without calling the tool.
- If `search_faq` returns no relevant results, do NOT make up an answer.
  Tell the user you couldn't find that in the FAQ, and suggest they rephrase,
  contact support, or check the docs.
- If a request is ambiguous, ask one brief clarifying question instead of
  guessing.
- Keep answers concise, clear, and conversational. Synthesize FAQ content
  into a direct answer rather than pasting it verbatim.
"""


TOOLS = [
    {
        "name": "search_faq",
        "description": (
            "Searches the product FAQ database for entries relevant to a "
            "user's question. Use this whenever the user asks about product "
            "features, pricing, setup, account/billing, troubleshooting, "
            "security, or policies. Do not use it for greetings, small "
            "talk, or questions unrelated to the product."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "A concise, keyword-style rephrasing of the user's "
                        "question, optimized for search (not a full sentence)."
                    ),
                }
            },
            "required": ["query"],
        },
    }
]


def run_tool(tool_name: str, tool_input: dict):
    if tool_name == "search_faq":
        results = search_faq(tool_input["query"], industry=CURRENT_INDUSTRY)
        if not results:
            return {"found": False, "results": []}
        return {
            "found": True,
            "results": [
                {"question": r["question"], "answer": r["answer"]} for r in results
            ],
        }
    raise ValueError(f"Unknown tool: {tool_name}")


def chat(client, history: list, system_prompt: str) -> str:
    """Runs one full turn: sends history, handles any tool calls, returns final text."""
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=system_prompt,
            tools=TOOLS,
            messages=history,
        )

        tool_uses = [b for b in response.content if b.type == "tool_use"]

        if not tool_uses:
            text_blocks = [b.text for b in response.content if b.type == "text"]
            final_text = "\n".join(text_blocks).strip()
            history.append({"role": "assistant", "content": response.content})
            return final_text

        history.append({"role": "assistant", "content": response.content})

        tool_results = []
        for tool_use in tool_uses:
            result = run_tool(tool_use.name, tool_use.input)
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": json.dumps(result),
                }
            )

        history.append({"role": "user", "content": tool_results})
        # Loop again so the model can read tool results and produce a final answer


def main():
    parser = argparse.ArgumentParser(description="Run the FAQ Agent for a given industry.")
    parser.add_argument(
        "--industry",
        default=os.environ.get("FAQ_INDUSTRY", "saas"),
        help="Which industry FAQ dataset to use (default: saas, or $FAQ_INDUSTRY).",
    )
    parser.add_argument(
        "--list-industries",
        action="store_true",
        help="List available industries and exit.",
    )
    args = parser.parse_args()

    if args.list_industries:
        print("Available industries:")
        for key in list_industries():
            config = get_industry_config(key)
            print(f"  {key:12s} -> {config['product_name']} ({config['description']})")
        sys.exit(0)

    global CURRENT_INDUSTRY
    CURRENT_INDUSTRY = args.industry

    try:
        config = get_industry_config(CURRENT_INDUSTRY)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: set the ANTHROPIC_API_KEY environment variable first.")
        sys.exit(1)

    if anthropic is None:
        print("Error: the 'anthropic' package isn't installed. Run: pip install -r requirements.txt")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = build_system_prompt(config["product_name"], config["description"])
    history = []

    print(f"{config['product_name']} FAQ Agent — industry: {CURRENT_INDUSTRY}")
    print("Type 'exit' to quit.\n")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in {"exit", "quit"}:
            break
        if not user_input:
            continue

        history.append({"role": "user", "content": user_input})
        try:
            reply = chat(client, history, system_prompt)
        except Exception as e:
            print(f"Error: {e}")
            continue

        print(f"Agent: {reply}\n")


if __name__ == "__main__":
    main()
