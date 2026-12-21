"""Plafond par source (fenêtre glissante d'une seconde) et mémoire des refus 429."""

from __future__ import annotations

import threading
import time
from collections import deque

#: Au-delà, on répond « quota atteint » au lieu de faire patienter l'appelant.
ATTENTE_MAX_S = 2.0
#: Un Retry-After aberrant ne doit pas couper une source plus d'une heure.
BLOCAGE_MAX_S = 3600.0
BLOCAGE_PAR_DEFAUT_S = 60.0


class Limiteur:
    def __init__(self, plafonds: dict[str, int], horloge=time.monotonic) -> None:
        self._plafonds = plafonds
        self._horloge = horloge
        self._appels: dict[str, deque[float]] = {hote: deque() for hote in plafonds}
        self._bloques: dict[str, float] = {}
        self._verrou = threading.Lock()

    def reserver(self, hote: str) -> float | None:
        """Secondes à attendre avant d'appeler, ou None si l'appel est refusé."""
        with self._verrou:
            maintenant = self._horloge()
            if self._bloques.get(hote, 0.0) > maintenant:
                return None
            file = self._appels[hote]
            while file and file[0] <= maintenant - 1.0:
                file.popleft()
            plafond = self._plafonds[hote]
            prevu = maintenant if len(file) < plafond else max(maintenant, file[-plafond] + 1.0)
            if prevu - maintenant > ATTENTE_MAX_S:
                return None
            file.append(prevu)
            return prevu - maintenant

    def bloquer(self, hote: str, secondes: float | None) -> None:
        duree = BLOCAGE_PAR_DEFAUT_S if secondes is None else min(secondes, BLOCAGE_MAX_S)
        with self._verrou:
            self._bloques[hote] = self._horloge() + duree

    def blocage(self, hote: str) -> float | None:
        with self._verrou:
            restant = self._bloques.get(hote, 0.0) - self._horloge()
        return restant if restant > 0 else None

    def reinitialiser(self) -> None:
        with self._verrou:
            self._bloques.clear()
            for file in self._appels.values():
                file.clear()
