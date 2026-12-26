# Example questions

These are the questions from [arthur-schnitzler/pmb-service#610](https://github.com/arthur-schnitzler/pmb-service/issues/610), with the tool calls that answer them. Numbers were checked against the live API.

## Did Schnitzler go to the cinema more often than to the theatre?

1. `search_entities(name="Schnitzler", entity_type="person")` → Arthur Schnitzler is id `2121`.
2. `count_relations_of_entity(entity_id=2121, related_type="event", group_by="related_kind", limit=100)`

Result (excerpt): `Theateraufführung` 1540 relations, `Filmvorführung` 815 relations. Theatre events are more frequent. Subtypes such as `Probe` are separate groups, so use `include_subtypes` to combine them.

## Which person had the most children?

1. `list_vocabulary(q="Elternteil", vocabulary_type="personperson")` → `ist Elternteil von` is id `1109`.
2. `rank_entities(relation="personperson", rank="source", relation_type="1109", limit=10)`

`rank="source"` ranks parents by number of children. The API counts relations, not verified children, so check the top entries before answering.

## How many people were born in Linz in the 19th century?

1. `search_entities(name="Linz", entity_type="place")` → Linz is id `332`.
2. `count_entities(entity_type="person", related_to=332, relation_type="88", start_year_from=1801, start_year_to=1900)`

Result: `total` 96 persons. `undated` is 2: persons who match the other filters but have no birth date. Mention them when answering. `relation_type` 88 ("geboren in") also matches its subtype "vielleicht geboren in", as shown in the `filters` of the response.
