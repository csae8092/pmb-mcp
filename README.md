# PMB MCP

An [MCP](https://modelcontextprotocol.io/) server that lets LLMs answer questions about the [PMB (Personen der Moderne Basis)](https://pmb.acdh.oeaw.ac.at/about/), a reference database of persons, places, institutions, events and works, mainly for Vienna around 1900. It counts and ranks, and also returns the entities and relations behind the numbers. It wraps the public [PMB statistics API](https://pmb.acdh.oeaw.ac.at/apis/api/stats/schema/) and needs no API key.

Examples of the questions it is meant for are collected in [docs/examples.md](docs/examples.md). They come from [arthur-schnitzler/pmb-service#610](https://github.com/arthur-schnitzler/pmb-service/issues/610) and [#612](https://github.com/arthur-schnitzler/pmb-service/issues/612).

## Tools

| Tool | Purpose |
| --- | --- |
| `search_entities` | Find PMB ids by name, first name or alternative names (needed for every id-based filter) |
| `get_entity` | Look up a PMB id: name, dates, professions, alternative names, GND/Wikidata uris |
| `count_entities` | Count persons, places, institutions, events or works with filters and groups |
| `count_relations_of_entity` | Count the relations of one entity, e.g. theatre vs. cinema events |
| `list_entities` | List the entities that `count_entities` counts, e.g. who was born in Linz |
| `list_relations_of_entity` | List the single relations of one entity, e.g. which films somebody saw |
| `rank_entities` | Rank entities by number of related entities, e.g. persons with the most children |
| `list_vocabulary` | Look up exact relation types, kinds and professions for filters |

Typical flow: `search_entities` → `list_vocabulary` (if a filter needs an exact type name) → `count_*` or `rank_entities` for numbers, `list_*` for the single results.

`search_entities`, `get_entity` and the `list_*` tools need a PMB with the endpoints of [pmb-service#612](https://github.com/arthur-schnitzler/pmb-service/issues/612).

## How to run

You need [uv](https://docs.astral.sh/uv/) and Python 3.14 (see `.python-version`).

```bash
uv sync
uv run my_server.py
```

The server is then available at `http://localhost:8000/mcp`.

To change the address or the data source, set these environment variables:

| Variable | Default |
| --- | --- |
| `MCP_HOST` | `0.0.0.0` (all network interfaces) |
| `MCP_PORT` | `8000` |
| `MCP_PATH` | `/mcp` |
| `PMB_BASE_URL` | `https://pmb.acdh.oeaw.ac.at` |

## Tests

```bash
uv run python -m unittest
```

## Connect a client

For example, with Claude Code:

```bash
claude mcp add --transport http pmb http://localhost:8000/mcp
```

## deployment

via <https://horizon.prefect.io/>

```bash
claude mcp add --transport http pmb-stats https://pmb-stats.fastmcp.app/mcp
```
