"""Exa-powered Blender documentation and example search."""

import os
from exa_py import Exa

_client: Exa | None = None


def _get_client() -> Exa:
    global _client
    if _client is None:
        _client = Exa(api_key=os.environ["EXA_API_KEY"])
    return _client


BLENDER_SOURCES = [
    "docs.blender.org",
    "blender.stackexchange.com",
    "blenderartists.org",
    "github.com/blender",
]


async def search_blender_docs(query: str, num_results: int = 5) -> list[dict]:
    """Search Blender documentation and community resources."""
    client = _get_client()

    results = client.search_and_contents(
        f"Blender geometry nodes {query}",
        num_results=num_results,
        include_domains=BLENDER_SOURCES,
        text={"max_characters": 1500},
    )

    return [
        {
            "title": r.title,
            "url": r.url,
            "text": r.text,
        }
        for r in results.results
    ]


async def search_node_examples(node_description: str) -> list[dict]:
    """Search for specific geometry node setups and tutorials."""
    client = _get_client()

    results = client.search_and_contents(
        f"Blender geometry nodes tutorial example: {node_description}",
        num_results=4,
        use_autoprompt=True,
        text={"max_characters": 2000},
    )

    return [
        {
            "title": r.title,
            "url": r.url,
            "text": r.text,
        }
        for r in results.results
    ]
