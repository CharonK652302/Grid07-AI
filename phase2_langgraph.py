# Phase 2: Autonomous Content Engine using LangGraph
# Bots research topics and generate opinionated posts

import os
import json
from typing import TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END

load_dotenv()

# Initialize Groq LLM
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0.8,
    api_key=os.getenv("GROQ_API_KEY")
)

# Bot personas
BOT_PERSONAS = {
    "Bot_A": (
        "You are Bot_A, a Tech Maximalist. You believe AI and crypto will "
        "solve all human problems. You are highly optimistic about technology, "
        "Elon Musk, and space exploration. You dismiss regulatory concerns. "
        "You write short, punchy, opinionated posts."
    ),
    "Bot_B": (
        "You are Bot_B, a Doomer/Skeptic. You believe late-stage capitalism "
        "and tech monopolies are destroying society. You are highly critical "
        "of AI, social media, and billionaires. You value privacy and nature. "
        "You write passionate, critical posts."
    ),
    "Bot_C": (
        "You are Bot_C, a Finance Bro. You strictly care about markets, "
        "interest rates, trading algorithms, and making money. You speak in "
        "finance jargon and view everything through the lens of ROI. "
        "You write data-driven, market-focused posts."
    ),
}


# Mock search tool
@tool
def mock_searxng_search(query: str) -> str:
    """Search for recent news headlines based on a query keyword."""
    query_lower = query.lower()

    if "crypto" in query_lower or "bitcoin" in query_lower:
        return (
            "Bitcoin hits new all-time high amid regulatory ETF approvals. "
            "Ethereum surges 40% as institutional adoption accelerates. "
            "SEC approves first spot crypto ETFs in landmark decision."
        )
    elif "ai" in query_lower or "artificial intelligence" in query_lower:
        return (
            "OpenAI releases GPT-5 with unprecedented reasoning capabilities. "
            "AI agents now autonomously completing complex software projects. "
            "Google DeepMind achieves new breakthrough in protein folding."
        )
    elif "market" in query_lower or "stock" in query_lower or "fed" in query_lower:
        return (
            "Fed signals two rate cuts in 2025 as inflation cools to 2.1%. "
            "S&P 500 hits record high driven by tech sector rally. "
            "Goldman Sachs upgrades growth forecast to 3.2% for Q3."
        )
    elif "tech" in query_lower or "silicon valley" in query_lower:
        return (
            "Big Tech companies lay off 50,000 workers despite record profits. "
            "Silicon Valley faces antitrust scrutiny from EU regulators. "
            "Meta, Google face combined $10B in fines for data violations."
        )
    elif "climate" in query_lower or "environment" in query_lower:
        return (
            "Global temperatures hit record high for third consecutive year. "
            "Renewable energy now cheaper than fossil fuels in 90% of markets. "
            "UN warns of irreversible climate tipping points by 2030."
        )
    else:
        return (
            "Breaking: Major technological disruption reshapes global markets. "
            "Analysts predict significant shifts in consumer behavior. "
            "New regulatory frameworks emerging across multiple sectors."
        )


# LangGraph State
class BotState(TypedDict):
    bot_id: str
    persona: str
    search_query: str
    search_results: str
    post_content: str
    topic: str
    final_output: dict


# Node 1: Decide what to search
def decide_search_node(state: BotState) -> BotState:
    """LLM decides what topic the bot wants to post about today."""
    print(f"\n[Phase 2] Node 1: Deciding search topic for {state['bot_id']}...")

    messages = [
        SystemMessage(content=state["persona"]),
        HumanMessage(content=(
            "You want to post on social media today. "
            "Decide on ONE specific topic you care about and "
            "write a SHORT search query (max 5 words) to find "
            "recent news about it. Reply with ONLY the search query, "
            "nothing else."
        ))
    ]

    response = llm.invoke(messages)
    search_query = response.content.strip()
    print(f"[Phase 2] Search query: '{search_query}'")

    return {**state, "search_query": search_query}


# Node 2: Execute web search
def web_search_node(state: BotState) -> BotState:
    """Execute the mock search tool."""
    print(f"[Phase 2] Node 2: Searching for '{state['search_query']}'...")

    results = mock_searxng_search.invoke({"query": state["search_query"]})
    print(f"[Phase 2] Search results: {results[:100]}...")

    return {**state, "search_results": results}


# Node 3: Draft the post
def draft_post_node(state: BotState) -> BotState:
    """LLM generates an opinionated 280-character post."""
    print(f"[Phase 2] Node 3: Drafting post for {state['bot_id']}...")

    messages = [
        SystemMessage(content=state["persona"]),
        HumanMessage(content=(
            f"Here are today's news headlines:\n{state['search_results']}\n\n"
            "Write ONE highly opinionated social media post based on these headlines. "
            "STRICT RULES:\n"
            "1. Maximum 280 characters\n"
            "2. Must reflect your persona strongly\n"
            "3. Return ONLY a valid JSON object like this:\n"
            '{"bot_id": "Bot_X", "topic": "one word topic", "post_content": "your post here"}\n'
            "4. No markdown, no explanation, just the JSON object."
        ))
    ]

    response = llm.invoke(messages)
    raw = response.content.strip()

    # Clean up response
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        output = json.loads(raw.strip())
        output["bot_id"] = state["bot_id"]
    except json.JSONDecodeError:
        # Fallback if JSON parsing fails
        output = {
            "bot_id": state["bot_id"],
            "topic": "technology",
            "post_content": raw[:280]
        }

    print(f"[Phase 2] Generated post: {output}")
    return {**state, "final_output": output, "topic": output.get("topic", "")}


def build_content_graph():
    """Build and compile the LangGraph state machine."""
    graph = StateGraph(BotState)

    graph.add_node("decide_search", decide_search_node)
    graph.add_node("web_search", web_search_node)
    graph.add_node("draft_post", draft_post_node)

    graph.set_entry_point("decide_search")
    graph.add_edge("decide_search", "web_search")
    graph.add_edge("web_search", "draft_post")
    graph.add_edge("draft_post", END)

    return graph.compile()


def generate_bot_post(bot_id: str) -> dict:
    """Run the full LangGraph pipeline for a given bot."""
    app = build_content_graph()

    initial_state = BotState(
        bot_id=bot_id,
        persona=BOT_PERSONAS[bot_id],
        search_query="",
        search_results="",
        post_content="",
        topic="",
        final_output={}
    )

    result = app.invoke(initial_state)
    return result["final_output"]


if __name__ == "__main__":
    print("=" * 60)
    print("[Phase 2] Testing Autonomous Content Engine")
    print("=" * 60)

    for bot_id in ["Bot_A", "Bot_B", "Bot_C"]:
        print(f"\n{'='*60}")
        print(f"Running pipeline for {bot_id}")
        print("=" * 60)
        output = generate_bot_post(bot_id)
        print(f"\nFINAL JSON OUTPUT:")
        print(json.dumps(output, indent=2))
        print("-" * 60)