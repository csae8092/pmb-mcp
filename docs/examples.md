# Example questions

These are the questions from [arthur-schnitzler/pmb-service#610](https://github.com/arthur-schnitzler/pmb-service/issues/610) and [#612](https://github.com/arthur-schnitzler/pmb-service/issues/612), with the tool calls that answer them. The numbers for #610 were checked against the live API, those for #612 against a local copy of the PMB data.

## Did Schnitzler go to the cinema more often than to the theatre?

1. `search_entities(name="Arthur Schnitzler", entity_type="person")` → Arthur Schnitzler is id `2121`.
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

To get the names instead of the number, call `list_entities` with the same arguments.

## Which films did Schnitzler see in 1922?

1. `search_entities(name="Arthur Schnitzler", entity_type="person")` → id `2121`.
2. `list_relations_of_entity(entity_id=2121, related_type="event", related_kind="Filmvorführung", year_from=1922, year_to=1922, include="work", limit=100)`

Result: `total` 33 screenings. The films are the works in `included`; 9 screenings have one:

- Erotikon (13.2.1922)
- Hintertreppe (25.2.1922)
- Flame of the Desert (12.4.1922)
- Der Sträfling von Cayenne (7.8.1922)
- Schminke (28.9.1922)
- Sodom und Gomorrha (5.10.1922)
- Dr. Mabuse, der Spieler (three parts: 10.10., 14.10. and 18.10.1922)

For the other 24 screenings the PMB does not record the film. Mention them when answering.
