"""Le serveur, lancé en stdio, annonce exactement les outils du catalogue."""

import asyncio
import sys
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from mcp_server.catalog import TOOL_NAMES

RACINE = Path(__file__).resolve().parents[1]


async def _lister():
    parametres = StdioServerParameters(
        command=sys.executable, args=[str(RACINE / "mcp_server" / "server.py")], cwd=str(RACINE)
    )
    async with stdio_client(parametres) as (lecture, ecriture):
        async with ClientSession(lecture, ecriture) as session:
            await session.initialize()
            return (await session.list_tools()).tools


class Protocole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outils = asyncio.run(asyncio.wait_for(_lister(), 60))

    def test_catalogue(self):
        self.assertEqual(tuple(o.name for o in self.outils), TOOL_NAMES)

    def test_lecture_seule(self):
        for outil in self.outils:
            with self.subTest(outil.name):
                self.assertTrue(outil.annotations.read_only_hint)
                self.assertFalse(outil.annotations.destructive_hint)


if __name__ == "__main__":
    unittest.main()
