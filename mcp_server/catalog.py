"""Catalogue des outils publiés : source unique des noms.

Repris du principe de `mcp_server/catalog.py` de `droit-francais-skill`. L'accord avec
les outils réellement enregistrés est vérifié par `tests/test_protocole.py`.
"""

from __future__ import annotations

#: Outils annoncés au client, dans l'ordre de déclaration du serveur.
TOOL_NAMES: tuple[str, ...] = ("commune", "entreprise", "statistique_locale")
