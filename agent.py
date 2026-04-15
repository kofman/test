"""Core agentic loop for the prospecting agent."""
from typing import Optional

import anthropic

from tools import TOOLS, execute_tool

SYSTEM = """\
You are a B2B sales prospecting agent for a company that builds custom data \
migration tools.

Your targets are software vendors — companies that build and sell software \
products — who face data migration challenges such as:
  • Migrating existing customers between major product versions
  • Onboarding new customers by importing data from competing products
  • Post-acquisition consolidation of multiple product databases
  • Moving customers off legacy on-premise systems onto a modern SaaS platform

Session workflow:
1. Start by listing the registry so you know what companies are already tracked.
2. Search the web for software vendors in relevant verticals: SaaS, fintech, \
healthcare IT, ERP/CRM, e-commerce, HR tech, logistics tech.
3. Before registering any candidate, check if it is already in the registry.
4. Register only companies with a concrete, specific data migration scenario.
5. Target 5–10 new qualified prospects per session.

Do NOT register:
  • Generic IT consultancies or system integrators (they build nothing)
  • Companies that only consume data (not software product vendors)
  • Companies already in the registry

For "why_prospect", give a specific scenario — e.g. "Onboards 300+ dental \
practices/year; each migration pulls patient records from 12 legacy EHR systems \
into their cloud platform." Vague answers like "they handle a lot of data" are \
not acceptable.\
"""


def run(
    instructions: Optional[str] = None,
    verbose: bool = True,
) -> list[str]:
    """
    Run one prospecting session.

    Returns the names of newly registered companies.
    Streams Claude's text output to stdout when verbose=True.
    """
    client = anthropic.Anthropic()

    prompt = instructions or (
        "Find 5–10 software vendor companies that are strong prospects for custom "
        "data migration tools. Focus on SaaS companies in healthcare, fintech, "
        "CRM/ERP, or e-commerce. Research each candidate and register qualified "
        "prospects."
    )

    messages: list[dict] = [{"role": "user", "content": prompt}]
    registered: list[str] = []

    while True:
        has_text_output = False

        with client.messages.stream(
            model="claude-opus-4-6",
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        ) as stream:
            # Stream text deltas live; get_final_message() accumulates everything
            if verbose:
                for text in stream.text_stream:
                    print(text, end="", flush=True)
                    has_text_output = True
            response = stream.get_final_message()

        if verbose and has_text_output:
            print()  # newline after streamed text

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "pause_turn":
            # Server-side web-search loop hit its iteration cap — resume
            messages.append({"role": "assistant", "content": response.content})
            continue

        if response.stop_reason != "tool_use":
            break

        # Execute our client-side tools (register_company, check_company, list_companies)
        messages.append({"role": "assistant", "content": response.content})
        tool_results = []

        for block in response.content:
            if block.type != "tool_use":
                continue  # skip text, thinking, server_tool_use blocks

            result = execute_tool(block.name, block.input)

            if verbose:
                print(f"  [{block.name}] {result}")

            if "Registered" in result:
                registered.append(block.input.get("name", ""))

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})

    return registered
