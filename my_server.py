import os
from typing import Annotated, Literal

import httpx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

PMB_BASE_URL = os.environ.get("PMB_BASE_URL", "https://pmb.acdh.oeaw.ac.at").rstrip("/")
STATS = "/apis/api/stats"
TIMEOUT = 60

INSTRUCTIONS = """\
Answers questions about the PMB (Personen der Moderne Basis), a reference
database of persons, places, institutions, events and works, mainly for Vienna
around 1900: statistics as well as the entities and relations behind them.

Workflow:
1. Resolve names to PMB ids with `search_entities` (e.g. Arthur Schnitzler is 2121),
   ids to names with `get_entity`. Ids are needed for `related_to` and `entity_id`.
2. Look up exact relation types, kinds and professions with `list_vocabulary`
   before filtering on them; filter values must match these names or ids.
3. "How many?": `count_entities` (filter and group a whole entity type),
   `count_relations_of_entity` (relations of one entity) or `rank_entities`
   (top entities by number of related entities).
4. "Which?": `list_entities` and `list_relations_of_entity` take the same filters
   as the two count tools and return the single entities or relations. Set
   `include` to get related entities of the results in the same call, e.g. the
   works performed at events. Do not list only to count.

Many entities and relations have no dates. Date filters leave them out, and the
response reports their number as `undated`. Mention this when answering. If
`truncated` is true there are more results: raise `limit` or use `offset`.
When only a year is known, `start_date` is an arbitrary day of it; quote
`start_date_written`. Link entities with their `url`.
"""

mcp = FastMCP("PMB", instructions=INSTRUCTIONS)

EntityType = Literal["person", "place", "institution", "event", "work"]
Gender = Literal["female", "male", "third gender", "unknown"]
Limit = Annotated[
    int,
    Field(ge=1, le=100, description="Maximum number of results; `truncated` tells if there are more."),
]
Offset = Annotated[
    int,
    Field(ge=0, description="Number of results to skip, to get the next page."),
]
Include = Annotated[
    EntityType | None,
    Field(description="Also return the entities of this type that are related to each listed entity, usually at most 10 each, as `included`. E.g. 'work' for the films or plays shown at events."),
]
Relation = Literal[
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
]
EntityId = Annotated[int, Field(ge=1, description="PMB id of the entity, e.g. 2121 for Arthur Schnitzler.")]

# filters shared by several tools
RelatedTo = Annotated[
    int | None,
    Field(description="PMB id of an entity the entities must be related to, e.g. 332 for Linz."),
]
RelationTypeToRelatedTo = Annotated[
    str | None,
    Field(description="Type of the relation to `related_to`, e.g. '88' for 'geboren in'. Id or exact name, see `list_vocabulary`."),
]
RelatedToRole = Annotated[
    Literal["source", "target"] | None,
    Field(description="Side of `related_to` in relations within one entity type. With 'ist Elternteil von', 'source' selects the children of `related_to`, 'target' its parents."),
]
IncludeSubplaces = Annotated[
    bool | None,
    Field(description="If `related_to` is a place: also use places that belong to it, e.g. districts of a city. Default false."),
]
Kind = Annotated[
    str | None,
    Field(description="Kind of place, institution, event or work. Id or exact name, see `list_vocabulary`."),
]
Profession = Annotated[
    str | None,
    Field(description="Profession, only for persons. Id or exact name, see `list_vocabulary`."),
]
GenderFilter = Annotated[Gender | None, Field(description="Only for persons.")]
IncludeSubtypes = Annotated[
    bool | None,
    Field(description="Whether types given as filter include their subtypes. Default true."),
]
StartYearFrom = Annotated[
    int | None,
    Field(ge=1, le=9999, description="First year (inclusive) of the start date: birth of a person, foundation of an institution, creation of a work, beginning of an event."),
]
StartYearTo = Annotated[
    int | None,
    Field(ge=1, le=9999, description="Last year (inclusive) of the start date."),
]
EndYearFrom = Annotated[
    int | None,
    Field(ge=1, le=9999, description="First year (inclusive) of the end date; for persons the date of death."),
]
EndYearTo = Annotated[
    int | None,
    Field(ge=1, le=9999, description="Last year (inclusive) of the end date."),
]
RelatedType = Annotated[
    EntityType | None,
    Field(description="Only relations to entities of this type."),
]
RelatedKind = Annotated[
    str | None,
    Field(description="Kind of the related entities, e.g. 'Theateraufführung' or 'Filmvorführung'. Id or exact name, see `list_vocabulary`. Includes subtypes by default."),
]
RelationType = Annotated[
    str | None,
    Field(description="Type of the relation, e.g. 'geboren in' or 'ist Elternteil von'. Id or exact name, see `list_vocabulary`."),
]
YearFrom = Annotated[
    int | None,
    Field(ge=1, le=9999, description="First year (inclusive) of the start date of the relation."),
]
YearTo = Annotated[
    int | None,
    Field(ge=1, le=9999, description="Last year (inclusive) of the start date of the relation."),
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

    try:
        detail = response.json()
    except ValueError:
        detail = response.text[:500]
    if response.status_code == 503:
        # tells whether the API is busy or the query took too long
        reason = detail.get("detail") if isinstance(detail, dict) else None
        retry = response.headers.get("Retry-After", "a few")
        raise ToolError(
            f"{reason or 'The PMB API is unavailable.'} Retry after {retry} seconds."
        )
    raise ToolError(f"PMB API returned HTTP {response.status_code}: {detail}")


@mcp.tool
async def search_entities(
    name: Annotated[
        str,
        Field(max_length=100, description="Words of the name in any order, e.g. 'Arthur Schnitzler', 'Linz' or 'Filmvorführung 1922'."),
    ],
    entity_type: Annotated[
        EntityType | None,
        Field(description="Only entities of this type. Default: all types."),
    ] = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict:
    """Find PMB ids by name. Call this before any filter that needs an id.

    Finds entities whose name, first name or alternative names (e.g. birth
    name, pseudonym) contain all words; exact matches come first. Returns
    `results` with `id`, `type`, `label`, `kind`, dates, `alternative_names`
    and `url`. Several entities can share a name; compare type, kind and dates
    and pick the id that matches the question.
    """

    return await _request(
        f"{STATS}/search/",
        {"q": name, "type": entity_type, "limit": limit, "offset": offset},
    )


@mcp.tool
async def get_entity(entity_id: EntityId) -> dict:
    """Look up the entity with a PMB id: name, type, kind, dates and `url`.

    Also returns gender and professions of persons, coordinates of places,
    `alternative_names` and `same_as` (uris, e.g. GND, Wikidata, Wikipedia).
    """

    return await _request(f"{STATS}/entities/{entity_id}/")


@mcp.tool
async def count_entities(
    entity_type: Annotated[
        EntityType,
        Field(description="What to count: persons, places, institutions, events or works."),
    ],
    related_to: RelatedTo = None,
    relation_type: RelationTypeToRelatedTo = None,
    related_to_role: RelatedToRole = None,
    include_subplaces: IncludeSubplaces = None,
    kind: Kind = None,
    profession: Profession = None,
    gender: GenderFilter = None,
    include_subtypes: IncludeSubtypes = None,
    start_year_from: StartYearFrom = None,
    start_year_to: StartYearTo = None,
    end_year_from: EndYearFrom = None,
    end_year_to: EndYearTo = None,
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
    entity_id: EntityId,
    related_type: RelatedType = None,
    related_kind: RelatedKind = None,
    relation_type: RelationType = None,
    group_by: Annotated[
        Literal["relation_type", "related_type", "related_kind"] | None,
        Field(description="Group relations by relation type, by type of the related entity, or by kind of the related entity (e.g. theatre vs. film events)."),
    ] = None,
    include_subtypes: IncludeSubtypes = None,
    year_from: YearFrom = None,
    year_to: YearTo = None,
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
async def list_entities(
    entity_type: Annotated[
        EntityType,
        Field(description="What to list: persons, places, institutions, events or works."),
    ],
    related_to: RelatedTo = None,
    relation_type: RelationTypeToRelatedTo = None,
    related_to_role: RelatedToRole = None,
    include_subplaces: IncludeSubplaces = None,
    kind: Kind = None,
    profession: Profession = None,
    gender: GenderFilter = None,
    include_subtypes: IncludeSubtypes = None,
    start_year_from: StartYearFrom = None,
    start_year_to: StartYearTo = None,
    end_year_from: EndYearFrom = None,
    end_year_to: EndYearTo = None,
    include: Include = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict:
    """List the persons, places, institutions, events or works matching all filters.

    The single entities that `count_entities` counts with the same filters,
    e.g. who was born in Linz in the 19th century. Ordered by start date,
    undated ones last.

    Returns `results` (`id`, `label`, `kind`, dates, `url` and, if asked for,
    `included`), `total`, `undated`, `filters` and `truncated`.
    """

    return await _request(
        f"{STATS}/list/{entity_type}/",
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
            "include": include,
            "limit": limit,
            "offset": offset,
        },
    )


@mcp.tool
async def list_relations_of_entity(
    entity_id: EntityId,
    related_type: RelatedType = None,
    related_kind: RelatedKind = None,
    relation_type: RelationType = None,
    include_subtypes: IncludeSubtypes = None,
    year_from: YearFrom = None,
    year_to: YearTo = None,
    include: Include = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict:
    """List the single relations of one entity with the related entities.

    Example: which films did Arthur Schnitzler (2121) see in 1922? Use
    related_type='event', related_kind='Filmvorführung', year_from=1922,
    year_to=1922, include='work', limit=100. The films are the works in
    `included`; for events without a work the film is not known.

    Returns `results` ordered by date, undated ones last (each with
    `relation_type` as seen from the entity, dates of the relation, the related
    `entity` and, if asked for, `included`), `total`, `undated`, `filters` and
    `truncated`.
    """

    return await _request(
        f"{STATS}/entities/{entity_id}/relations/list/",
        {
            "related_type": related_type,
            "related_kind": related_kind,
            "relation_type": relation_type,
            "include_subtypes": include_subtypes,
            "year_from": year_from,
            "year_to": year_to,
            "include": include,
            "limit": limit,
            "offset": offset,
        },
    )


@mcp.tool
async def rank_entities(
    relation: Annotated[
        Relation,
        Field(description="Entity types of source and target, e.g. 'personperson' for relations between persons."),
    ],
    rank: Annotated[
        Literal["source", "target"],
        Field(description="Which side is ranked. With 'ist Elternteil von', 'source' ranks parents by number of children; 'target' ranks children by number of parents."),
    ] = "source",
    relation_type: RelationType = None,
    partner_kind: Annotated[
        str | None,
        Field(description="Kind of the entities on the other side. Id or exact name, see `list_vocabulary`."),
    ] = None,
    include_subtypes: IncludeSubtypes = None,
    year_from: YearFrom = None,
    year_to: YearTo = None,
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
    vocabulary_type: Annotated[
        Relation | Literal["place", "institution", "event", "work", "profession"],
        Field(description="What to list: relation types (e.g. 'personperson'), kinds of place/institution/event/work, or 'profession'."),
    ],
    q: Annotated[
        str | None,
        Field(description="Part of the name to search for, e.g. 'Kino' or 'Elternteil'."),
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
