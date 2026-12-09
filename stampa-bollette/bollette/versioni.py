"""Storico versioni di template e configurazione, con ripristino (rollback).

Ogni versione e' una copia delle cartelle config/ e templates/ dentro
.versioni/<id>/ con una descrizione in registro.json. Non serve git.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

CARTELLE = ("config", "templates")


class Versioni:
    def __init__(self, radice: str | Path):
        self.radice = Path(radice)
        self.cartella = self.radice / ".versioni"
        self.registro = self.cartella / "registro.json"

    def _leggi(self) -> list[dict]:
        if not self.registro.exists():
            return []
        return json.loads(self.registro.read_text(encoding="utf-8"))

    def _scrivi(self, voci: list[dict]):
        self.cartella.mkdir(parents=True, exist_ok=True)
        self.registro.write_text(json.dumps(voci, indent=2, ensure_ascii=False), encoding="utf-8")

    def elenco(self) -> list[dict]:
        return self._leggi()

    def salva(self, descrizione: str, autore: str = "utente") -> dict:
        voci = self._leggi()
        n = (max((v["numero"] for v in voci), default=0)) + 1
        vid = f"v{n:04d}"
        dest = self.cartella / vid
        for c in CARTELLE:
            if (self.radice / c).exists():
                shutil.copytree(self.radice / c, dest / c)
        voce = {"id": vid, "numero": n, "data": datetime.now().isoformat(timespec="seconds"),
                "descrizione": descrizione, "autore": autore}
        voci.append(voce)
        self._scrivi(voci)
        return voce

    def ripristina(self, vid: str) -> dict:
        voci = self._leggi()
        if not any(v["id"] == vid for v in voci):
            raise ValueError(f"versione {vid} inesistente")
        sorgente = self.cartella / vid
        backup = self.salva(f"situazione prima del ripristino di {vid}", "sistema")
        for c in CARTELLE:
            if (sorgente / c).exists():
                shutil.rmtree(self.radice / c, ignore_errors=True)
                shutil.copytree(sorgente / c, self.radice / c)
        return {"ripristinata": vid, "backup_precedente": backup["id"]}
