"""Tool definitions (passed to Claude) and client-side tool handlers."""
from db import Company, company_exists, get_count, list_companies, register_company

# All tools available to the agent.
# web_search is a server-side Anthropic tool — the API executes it automatically.
# The other three are client-side: our code executes them when Claude calls them.
TOOLS = [
    {
        "type": "web_search_20260209",
        "name": "web_search",
    },
    {
        "name": "register_company",
        "description": (
            "Register a software vendor as a sales prospect in the registry. "
            "Call this only after confirming the company has a clear data-migration "
            "pain point and is not already in the registry."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Company name",
                },
                "website": {
                    "type": "string",
                    "description": "Company website URL",
                },
                "description": {
                    "type": "string",
                    "description": "What the company does (1–2 sentences)",
                },
                "why_prospect": {
                    "type": "string",
                    "description": (
                        "Specific reason this company needs data migration tools — "
                        "describe the actual migration scenario, not just 'they handle data'."
                    ),
                },
                "industry": {
                    "type": "string",
                    "description": "Industry vertical (e.g. Healthcare SaaS, Fintech, ERP)",
                },
                "size_estimate": {
                    "type": "string",
                    "enum": ["startup", "SMB", "mid-market", "enterprise"],
                    "description": "Estimated company size",
                },
                "source_url": {
                    "type": "string",
                    "description": "URL where this company was discovered",
                },
            },
            "required": ["name", "description", "why_prospect"],
        },
    },
    {
        "name": "check_company",
        "description": "Check whether a company is already in the prospect registry.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Company name to look up",
                },
            },
            "required": ["name"],
        },
    },
    {
        "name": "list_companies",
        "description": "List companies already in the prospect registry.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of entries to return (default 20)",
                },
            },
        },
    },
]


def execute_tool(name: str, tool_input: dict) -> str:
    """Route a client-side tool call to the appropriate handler."""
    if name == "register_company":
        company = Company(
            name=tool_input["name"],
            website=tool_input.get("website"),
            description=tool_input.get("description"),
            why_prospect=tool_input.get("why_prospect"),
            industry=tool_input.get("industry"),
            size_estimate=tool_input.get("size_estimate"),
            source_url=tool_input.get("source_url"),
        )
        _, message = register_company(company)
        return message

    if name == "check_company":
        n = tool_input["name"]
        exists = company_exists(n)
        return (
            f"'{n}' is already in the registry."
            if exists
            else f"'{n}' is not yet in the registry."
        )

    if name == "list_companies":
        limit = tool_input.get("limit", 20)
        companies = list_companies(limit)
        total = get_count()
        if not companies:
            return "The registry is empty."
        lines = [f"Registry ({total} total):"]
        for c in companies:
            lines.append(
                f"  • {c['name']} | {c.get('industry', '—')} | {c.get('website', '—')}"
            )
        return "\n".join(lines)

    return f"Unknown tool: {name}"
