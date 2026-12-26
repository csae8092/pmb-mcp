import os
from typing import Annotated, Literal

import httpx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

PMB_BASE_URL = os.environ.get("PMB_BASE_URL", "https://pmb.acdh.oeaw.ac.at").rstrip("/")
PMB_ENTITY_PAGE = PMB_BASE_URL + "/entity/{id}/"
STATS = "/apis/api/stats"
TIMEOUT = 60

INSTRUCTIONS = """\
Answers statistical questions about the PMB (Personen der Moderne Basis), a
reference database of persons, places, institutions, events and works, mainly
for Vienna around 1900.

Workflow:
1. Resolve names to PMB ids with `search_entities` (e.g. Arthur Schnitzler is 2121).
   Ids are needed for every filter that takes `related_to` or an entity id.
2. Look up exact relation types, kinds and professions with `list_vocabulary`
   before filtering on them; filter values must match these names or ids.
3. Count with `count_entities` (filter and group a whole entity type),
   `count_relations_of_entity` (relations of one entity), or `rank_entities`
   (top entities by number of related entities).

Many entities have no dates. Counts for date filters or date groups exclude
them, and the response reports them as `undated`. Mention this when answering.
"""

mcp = FastMCP("PMB", instructions=INSTRUCTIONS)

EntityType = Literal["person", "place", "institution", "event", "work"]
Gender = Literal["female", "male", "third gender", "unknown"]
Limit = Annotated[
    int,
    Field(ge=1, le=100, description="Maximum number of results; `truncated` tells if there are more."),
]


async def _request(path: str, params: dict | None = None) -> dict:
    """GET a PMB endpoint and return its JSON. Errors become ToolErrors."""

    clean = {}
    for key, value in (params or {}).items():
        if value is None:
            continue
        if isinstance(value, bool):
            value = "true" if value else "false"
        clean[key] = value

    try:
        async with httpx.AsyncClient(base_url=PMB_BASE_URL, timeout=TIMEOUT) as client:
            response = await client.get(path, params=clean)
    except httpx.HTTPError as exc:
        raise ToolError(f"Could not reach the PMB API: {exc}") from exc

    if response.status_code == 200:
        return response.json()

    if response.status_code == 503:
        retry = response.headers.get("Retry-After", "a few seconds")
        raise ToolError(
            f"The PMB API is busy or the query was cancelled. Retry after {retry}, "
            "or narrow the query."
        )

    try:
        detail = response.json()
    except ValueError:
        detail = response.text[:500]
    raise ToolError(f"PMB API returned HTTP {response.status_code}: {detail}")


@mcp.tool
async def search_entities(
    name: Annotated[
        str,
        Field(description="Name or part of a name, e.g. 'Schnitzler' or 'Linz'."),
    ],
    entity_type: Annotated[
        EntityType,
        Field(description="What kind of entity to look for."),
    ] = "person",
    limit: Annotated[
        int,
        Field(ge=1, le=100, description="Maximum number of matches to return."),
    ] = 20,
) -> dict:
    """Find PMB ids by name. Call this before any filter that needs an id.

    Returns matches with `id`, `name`, dates when known, and the `url` of the
    entity page. Several persons can share a name; compare the dates and pick
    the id that matches the question. Use the id as `related_to` in
    `count_entities` or as `entity_id` in `count_relations_of_entity`.
    """

    data = await _request(
        f"/apis/api/entities/{entity_type}/",
        {"name": name, "format": "json", "limit": limit},
    )
    results = [
        {
            "id": item["id"],
            "name": item.get("name"),
            "first_name": item.get("first_name"),
            "start_date": item.get("start_date"),
            "end_date": item.get("end_date"),
            "url": PMB_ENTITY_PAGE.format(id=item["id"]),
        }
        for item in data.get("results", [])
    ]
    return {
        "entity_type": entity_type,
        "count": data.get("count"),
        "results": results,
    }


@mcp.tool
async def count_entities(
    entity_type: Annotated[
        EntityType,
        Field(description="What to count: persons, places, institutions, events or works."),
    ],
    related_to: Annotated[
        int | None,
        Field(description="PMB id of an entity the counted entities must be related to, e.g. 332 for Linz."),
    ] = None,
    relation_type: Annotated[
        str | None,
        Field(description="Type of the relation to `related_to`, e.g. '88' for 'geboren in'. Id or exact name, see `list_vocabulary`."),
    ] = None,
    related_to_role: Annotated[
        Literal["source", "target"] | None,
        Field(description="Side of `related_to` in relations within one entity type. With 'ist Elternteil von', 'source' counts the children of `related_to`, 'target' its parents."),
    ] = None,
    include_subplaces: Annotated[
        bool | None,
        Field(description="If `related_to` is a place: also count places that belong to it, e.g. districts of a city. Default false."),
    ] = None,
    kind: Annotated[
        str | None,
        Field(description="Kind of place, institution, event or work. Id or exact name, see `list_vocabulary`."),
    ] = None,
    profession: Annotated[
        str | None,
        Field(description="Profession, only for persons. Id or exact name, see `list_vocabulary`."),
    ] = None,
    gender: Annotated[
        Gender | None,
        Field(description="Only for persons."),
    ] = None,
    include_subtypes: Annotated[
        bool | None,
        Field(description="Whether types given as filter include their subtypes. Default true."),
    ] = None,
    start_year_from: Annotated[
        int | None,
        Field(ge=1, le=9999, description="First year (inclusive) of the start date: birth of a person, foundation of an institution, creation of a work, beginning of an event."),
    ] = None,
    start_year_to: Annotated[
        int | None,
        Field(ge=1, le=9999, description="Last year (inclusive) of the start date."),
    ] = None,
    end_year_from: Annotated[
        int | None,
        Field(ge=1, le=9999, description="First year (inclusive) of the end date; for persons the date of death."),
    ] = None,
    end_year_to: Annotated[
        int | None,
        Field(ge=1, le=9999, description="Last year (inclusive) of the end date."),
    ] = None,
    group_by: Annotated[
        Literal[
            "kind",
            "profession",
            "gender",
            "start_year",
            "start_decade",
            "start_century",
            "end_year",
            "end_decade",
            "end_century",
        ] | None,
        Field(description="Group the counts. Largest groups first for kind, profession and gender; date groups chronologically. A person with several professions is counted in each."),
    ] = None,
    limit: Limit = 20,
) -> dict:
    """Count persons, places, institutions, events or works matching all filters.

    Use this for questions like "how many persons were born in Linz in the
    19th century" (related_to=<Linz id>, relation_type='88',
    start_year_from=1801, start_year_to=1900) or "how many women were
    professionally active" (group_by='profession', gender='female').

    Returns `total` (distinct entities), `undated` (entities that match the
    other filters but have no date that is filtered or grouped by; they are
    not counted in `results`), `results` (groups with `label` and `count`),
    `filters` (as understood by the API), and `truncated`.
    """

    return await _request(
        f"{STATS}/counts/{entity_type}/",
        {
            "related_to": related_to,
            "relation_type": relation_type,
            "related_to_role": related_to_role,
            "include_subplaces": include_subplaces,
            "kind": kind,
            "profession": profession,
            "gender": gender,
            "include_subtypes": include_subtypes,
            "start_year_from": start_year_from,
            "start_year_to": start_year_to,
            "end_year_from": end_year_from,
            "end_year_to": end_year_to,
            "group_by": group_by,
            "limit": limit,
        },
    )


@mcp.tool
async def count_relations_of_entity(
    entity_id: Annotated[int, Field(description="PMB id of the entity, e.g. 2121 for Arthur Schnitzler.")],
    related_type: Annotated[
        EntityType | None,
        Field(description="Only relations to entities of this type."),
    ] = None,
    related_kind: Annotated[
        str | None,
        Field(description="Kind of the related entities, e.g. 'Theateraufführung' or 'Filmvorführung'. Id or exact name, see `list_vocabulary`. Includes subtypes by default."),
    ] = None,
    relation_type: Annotated[
        str | None,
        Field(description="Type of the relation, e.g. 'geboren in'. Id or exact name, see `list_vocabulary`."),
    ] = None,
    group_by: Annotated[
        Literal["relation_type", "related_type", "related_kind"] | None,
        Field(description="Group relations by relation type, by type of the related entity, or by kind of the related entity (e.g. theatre vs. film events)."),
    ] = None,
    include_subtypes: Annotated[
        bool | None,
        Field(description="Whether types given as filter include their subtypes. Default true."),
    ] = None,
    year_from: Annotated[
        int | None,
        Field(ge=1, le=9999, description="First year (inclusive) of the start date of the relation."),
    ] = None,
    year_to: Annotated[
        int | None,
        Field(ge=1, le=9999, description="Last year (inclusive) of the start date of the relation."),
    ] = None,
    limit: Limit = 20,
) -> dict:
    """Count the relations of one entity, optionally grouped.

    Example: did Arthur Schnitzler (2121) go to the cinema more often than to
    the theatre? Use related_type='event' with group_by='related_kind' and
    compare 'Filmvorführung' with 'Theateraufführung'.

    Returns `total` (relations), `entities` (distinct related entities),
    `results` (groups with `label`, `relations`, `entities`), `filters`, and
    `truncated`. Subtypes appear as separate groups; `parent` shows the parent
    type.
    """

    return await _request(
        f"{STATS}/entities/{entity_id}/relations/",
        {
            "related_type": related_type,
            "related_kind": related_kind,
            "relation_type": relation_type,
            "group_by": group_by,
            "include_subtypes": include_subtypes,
            "year_from": year_from,
            "year_to": year_to,
            "limit": limit,
        },
    )


@mcp.tool
async def rank_entities(
    relation: Annotated[
        Literal[
            "eventevent",
            "eventwork",
            "institutionevent",
            "institutioninstitution",
            "institutionplace",
            "institutionwork",
            "personevent",
            "personinstitution",
            "personperson",
            "personplace",
            "personwork",
            "placeevent",
            "placeplace",
            "placework",
            "workwork",
        ],
        Field(description="Entity types of source and target, e.g. 'personperson' for relations between persons."),
    ],
    rank: Annotated[
        Literal["source", "target"],
        Field(description="Which side is ranked. With 'ist Elternteil von', 'source' ranks parents by number of children; 'target' ranks children by number of parents."),
    ] = "source",
    relation_type: Annotated[
        str | None,
        Field(description="Type of the relation, e.g. 'ist Elternteil von'. Id or exact name, see `list_vocabulary`."),
    ] = None,
    partner_kind: Annotated[
        str | None,
        Field(description="Kind of the entities on the other side. Id or exact name, see `list_vocabulary`."),
    ] = None,
    include_subtypes: Annotated[
        bool | None,
        Field(description="Whether types given as filter include their subtypes. Default true."),
    ] = None,
    year_from: Annotated[
        int | None,
        Field(ge=1, le=9999, description="First year (inclusive) of the start date of the relation."),
    ] = None,
    year_to: Annotated[
        int | None,
        Field(ge=1, le=9999, description="Last year (inclusive) of the start date of the relation."),
    ] = None,
    limit: Limit = 20,
) -> dict:
    """Rank entities by how many distinct entities they are related to.

    Example: which person had the most children? Use relation='personperson',
    relation_type=<id of 'ist Elternteil von'>, rank='source'.

    Symmetric relations (e.g. 'ist befreundet mit') are stored in one direction
    only, so ranking one side of them is incomplete.

    Returns `results` (each with `entity`, `partners` = distinct related
    entities, `relations`), `total`, `filters`, and `truncated`.
    """

    return await _request(
        f"{STATS}/rankings/{relation}/",
        {
            "rank": rank,
            "relation_type": relation_type,
            "partner_kind": partner_kind,
            "include_subtypes": include_subtypes,
            "year_from": year_from,
            "year_to": year_to,
            "limit": limit,
        },
    )


@mcp.tool
async def list_vocabulary(
    q: Annotated[
        str | None,
        Field(description="Part of the name to search for, e.g. 'Kino' or 'Elternteil'."),
    ] = None,
    vocabulary_type: Annotated[
        Literal[
            "eventevent",
            "eventwork",
            "institutionevent",
            "institutioninstitution",
            "institutionplace",
            "institutionwork",
            "personevent",
            "personinstitution",
            "personperson",
            "personplace",
            "personwork",
            "placeevent",
            "placeplace",
            "placework",
            "workwork",
            "place",
            "institution",
            "event",
            "work",
            "profession",
        ] | None,
        Field(description="What to list: relation types (e.g. 'personperson'), kinds of place/institution/event/work, or 'profession'."),
    ] = None,
    limit: Limit = 50,
) -> dict:
    """Find the ids and German names of relation types, kinds and professions.

    Use this before filtering on `relation_type`, `kind`, `related_kind`,
    `partner_kind` or `profession`: the filter accepts an id or an exact name,
    and this shows which ones exist.
    """

    return await _request(
        f"{STATS}/vocabulary/",
        {"q": q, "type": vocabulary_type, "limit": limit},
    )


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host=os.environ.get("MCP_HOST", "0.0.0.0"),
        port=int(os.environ.get("MCP_PORT", "8000")),
        path=os.environ.get("MCP_PATH", "/mcp"),
    )
