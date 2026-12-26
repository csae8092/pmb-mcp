"""Run with `uv run python -m unittest`; the PMB API is mocked."""

import unittest
from functools import partial
from unittest import mock

import httpx
from fastmcp import Client
from fastmcp.exceptions import ToolError

import my_server


class ServerTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.requests = []
        self.response = httpx.Response(200, json={"results": []})

        def handler(request):
            self.requests.append(request)
            return self.response

        transport = httpx.MockTransport(handler)
        patcher = mock.patch.object(
            my_server.httpx, "AsyncClient", partial(httpx.AsyncClient, transport=transport)
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    async def call(self, tool, **arguments):
        """Returns path and parameters of the request to the PMB."""
        async with Client(my_server.mcp) as client:
            await client.call_tool(tool, arguments)
        url = self.requests[-1].url
        return url.path.removeprefix("/apis/api/stats/"), dict(url.params)

    async def test_search(self):
        self.assertEqual(
            await self.call("search_entities", name="Arthur Schnitzler"),
            ("search/", {"q": "Arthur Schnitzler", "limit": "20", "offset": "0"}),
        )
        _, params = await self.call("search_entities", name="Linz", entity_type="place")
        self.assertEqual(params["type"], "place")

    async def test_get_entity(self):
        self.assertEqual(await self.call("get_entity", entity_id=2121), ("entities/2121/", {}))

    async def test_list_relations(self):
        path, params = await self.call(
            "list_relations_of_entity",
            entity_id=2121,
            related_type="event",
            related_kind="Filmvorführung",
            year_from=1922,
            year_to=1922,
            include="work",
            limit=100,
        )
        self.assertEqual(path, "entities/2121/relations/list/")
        self.assertEqual(
            params,
            {
                "related_type": "event",
                "related_kind": "Filmvorführung",
                "year_from": "1922",
                "year_to": "1922",
                "include": "work",
                "limit": "100",
                "offset": "0",
            },
        )

    async def test_list_and_count_take_the_same_filters(self):
        filters = {
            "related_to": 332,
            "relation_type": "88",
            "include_subplaces": True,
            "start_year_from": 1801,
        }
        path, listed = await self.call("list_entities", entity_type="person", **filters)
        self.assertEqual(path, "list/person/")
        path, counted = await self.call("count_entities", entity_type="person", **filters)
        self.assertEqual(path, "counts/person/")
        self.assertEqual(listed.pop("offset"), "0")
        self.assertEqual(listed, counted)
        self.assertEqual(listed["include_subplaces"], "true")

    async def test_vocabulary_type_is_required(self):
        with self.assertRaises(ToolError):
            await self.call("list_vocabulary", q="Kino")
        self.assertEqual(self.requests, [])

    async def test_errors(self):
        self.response = httpx.Response(400, json={"kind": ["unknown kind"]})
        with self.assertRaisesRegex(ToolError, "unknown kind"):
            await self.call("count_entities", entity_type="work", kind="hansi")
        self.response = httpx.Response(
            503, json={"detail": "The query took too long."}, headers={"Retry-After": "5"}
        )
        with self.assertRaisesRegex(ToolError, "took too long. Retry after 5 seconds"):
            await self.call("count_entities", entity_type="work")
        self.response = httpx.Response(503, text="<html>")
        with self.assertRaisesRegex(ToolError, "unavailable"):
            await self.call("count_entities", entity_type="work")


if __name__ == "__main__":
    unittest.main()
