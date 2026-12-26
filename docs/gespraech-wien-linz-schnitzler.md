# Gespräch: PMB-Abfragen zu Geburten und Schnitzlers Kinobesuchen

Dieses Dokument fasst die Abfragen aus einem Gespräch mit dem pmb-stats-MCP-Server zusammen. Verwendet wurde ausschließlich pmb-mcp.

## 1. Geburten in Wien und Linz im Jahr 1900

Frage: In welcher Stadt wurden im Jahr 1900 mehr Menschen geboren, Wien oder Linz?

| Ort | IDs | Personen mit Geburtsjahr 1900 | Ohne Datum |
|---|---|---|---|
| Wien | Ort 50 | 51 | 19 |
| Linz | Ort 332 | 0 | 2 |

- Relation: „geboren in“ (ID 88). Mit der Untertyp-Relation „vielleicht geboren in“ (ID 1900) ergibt sich für Wien dasselbe Ergebnis (51).
- Für Linz gibt es 2 Personen in der Dekade 1900–1909, aber keine mit Geburtsjahr genau 1900.

## 2. Vergleich nach Geburtsjahr, 1895–1905

| Jahr | Wien | Linz |
|---|---|---|
| 1895 | 53 | 1 |
| 1896 | 48 | 0 |
| 1897 | 42 | 0 |
| 1898 | 41 | 2 |
| 1899 | 38 | 0 |
| 1900 | 51 | 0 |
| 1901 | 33 | 0 |
| 1902 | 34 | 0 |
| 1903 | 31 | 1 |
| 1904 | 24 | 0 |
| 1905 | 20 | 0 |

Wien liegt in jedem Jahr deutlich vor Linz. Linz hat in diesem Zeitraum insgesamt nur 4 datierte Geburten. Das spiegelt vor allem den Datenbestand der PMB wider.

## 3. Arthur Schnitzler (ID 2121): Theater oder Kino im Jahr 1922

Frage: Ging Schnitzler 1922 öfter ins Kino oder ins Theater?

- Theater (Theateraufführungen inklusive Untertypen): 61 Ereignisse
  - Darin enthalten: 13 Proben (10 Generalproben, 3 Proben). Ohne Proben: etwa 48 Aufführungen.
- Kino (Filmvorführungen, Filmpremieren, Filmuraufführungen): 33 Ereignisse

Ergebnis: Schnitzler war 1922 häufiger im Theater als im Kino. Die Zählung beruht auf den in der PMB erfassten Ereignissen.

## 4. Welche Filme sah Schnitzler 1922?

Die Personenabfrage liefert nur Anzahlen, keine einzelnen Ereignisse. Über die Werk-Ereignis-Verbindungen (Filmwerke, Jahr 1922) fanden sich 9 Filmvorführungen:

- Erotikon (13.2.1922)
- Hintertreppe (25.2.1922)
- Flame of the Desert (12.4.1922)
- Der Sträfling von Cayenne (7.8.1922)
- Schminke (28.9.1922)
- Sodom und Gomorrha (5.10.1922)
- Dr. Mabuse, der Spieler (Teil 1, 10.10.1922)
- Dr. Mabuse, der Spieler (Teil 2, 14.10.1922)
- Dr. Mabuse, der Spieler (Teil 3, 18.10.1922)

Offen: Es ist nicht bestätigt, dass Schnitzler bei diesen Vorführungen war. Die Abfrage liefert alle Filmereignisse 1922. Außerdem sind von seinen 33 Filmereignissen nur 9 mit einem Filmwerk verknüpft. Zur Prüfung könnten die einzelnen Ereignisse auf der PMB-Seite geöffnet werden, zum Beispiel https://pmb.acdh.oeaw.ac.at/entity/210589/.

## Hinweise zu den Werkzeugen

- `count_entities`: Zählung von Personen, Orten usw. mit Filtern (Ort, Relationstyp, Jahr).
- `count_relations_of_entity`: Zählung der Relationen einer Entität, gruppiert nach Art des verknüpften Ereignisses. Liefert keine Einzelliste.
- `rank_entities`: Rangliste nach Anzahl verknüpfter Entitäten. Eignet sich für die Werk-Ereignis-Suche.
- `search_entities` findet keine Ereignisse über Titelbestandteile wie „Film“.
