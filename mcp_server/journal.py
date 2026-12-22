"""Pseudonymes pour les journaux : jamais de SIREN ni de SIRET en clair.

Principe repris de `_pseudonym` de `droit-francais-skill`, avec un sel propre à chaque
processus : un numéro Sirene se retrouve sinon par essais successifs.
"""

from __future__ import annotations

import hashlib
import secrets

_SEL = secrets.token_bytes(16)


def pseudonyme(valeur: str) -> str:
    return hashlib.sha256(_SEL + valeur.encode("utf-8")).hexdigest()[:12]
