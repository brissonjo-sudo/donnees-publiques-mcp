"""Cache en mémoire, borné en nombre et en volume, jamais écrit sur disque."""

from __future__ import annotations

import json
import threading
import time
from collections import OrderedDict
from typing import Any

ENTREES_MAX = 256
#: Volume total, en caractères de JSON. Les objets Python pèsent plusieurs fois plus :
#: ce plafond borne l'occupation à quelques dizaines de Mo.
VOLUME_MAX = 8 * 1024 * 1024


class Cache:
    def __init__(self, horloge=time.monotonic, entrees_max: int = ENTREES_MAX,
                 volume_max: int = VOLUME_MAX) -> None:
        self._horloge = horloge
        self._max = entrees_max
        self._volume_max = volume_max
        self.volume = 0
        self._entrees: OrderedDict[str, tuple[float, int, Any]] = OrderedDict()
        self._verrou = threading.Lock()

    def _retirer(self, cle: str) -> None:
        self.volume -= self._entrees.pop(cle)[1]

    def lire(self, cle: str) -> Any | None:
        with self._verrou:
            entree = self._entrees.get(cle)
            if entree is None:
                return None
            if entree[0] <= self._horloge():
                self._retirer(cle)
                return None
            self._entrees.move_to_end(cle)
            return entree[2]

    def ecrire(self, cle: str, valeur: Any, duree: float) -> None:
        if duree <= 0:
            return
        poids = len(json.dumps(valeur, ensure_ascii=False, default=str))
        if poids > self._volume_max:
            return
        with self._verrou:
            if cle in self._entrees:
                self._retirer(cle)
            self._entrees[cle] = (self._horloge() + duree, poids, valeur)
            self.volume += poids
            while len(self._entrees) > self._max or self.volume > self._volume_max:
                self._retirer(next(iter(self._entrees)))

    def vider(self) -> None:
        with self._verrou:
            self._entrees.clear()
            self.volume = 0
