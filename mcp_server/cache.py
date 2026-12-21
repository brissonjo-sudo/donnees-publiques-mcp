"""Cache en mémoire, borné, jamais écrit sur disque."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Any

ENTREES_MAX = 256


class Cache:
    def __init__(self, horloge=time.monotonic, entrees_max: int = ENTREES_MAX) -> None:
        self._horloge = horloge
        self._max = entrees_max
        self._entrees: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._verrou = threading.Lock()

    def lire(self, cle: str) -> Any | None:
        with self._verrou:
            entree = self._entrees.get(cle)
            if entree is None:
                return None
            if entree[0] <= self._horloge():
                del self._entrees[cle]
                return None
            self._entrees.move_to_end(cle)
            return entree[1]

    def ecrire(self, cle: str, valeur: Any, duree: float) -> None:
        if duree <= 0:
            return
        with self._verrou:
            self._entrees[cle] = (self._horloge() + duree, valeur)
            self._entrees.move_to_end(cle)
            while len(self._entrees) > self._max:
                self._entrees.popitem(last=False)

    def vider(self) -> None:
        with self._verrou:
            self._entrees.clear()
