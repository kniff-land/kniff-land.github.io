"""Parser generico per flussi a record a lunghezza fissa.

Tutte le posizioni dei campi stanno nel file YAML del tracciato
(config/tracciato_*.yaml): qui non c'e' nessuna colonna scritta a mano.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterator

import yaml


def numero_it(testo: str) -> Decimal | None:
    """'1.032,60' -> Decimal('1032.60'); stringa vuota -> None."""
    t = testo.strip()
    if not t:
        return None
    t = t.replace(".", "").replace(",", ".")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def converti(valore: str, tipo: str):
    if tipo == "numero":
        return numero_it(valore)
    if tipo == "intero":
        v = valore.strip()
        return int(v) if v.lstrip("-").isdigit() else None
    return valore.strip()


@dataclass
class Record:
    codice: str          # es. "02001"
    tipo: str            # es. "02" oppure "TI"
    prog: str            # es. "001"
    nome: str            # nome logico dal tracciato
    riga: str            # riga originale (senza a capo)
    campi: dict = field(default_factory=dict)

    def __getitem__(self, k):
        return self.campi.get(k)

    def get(self, k, default=None):
        v = self.campi.get(k)
        return default if v in (None, "") else v


@dataclass
class Documento:
    """Una bolletta: l'elenco ordinato dei suoi record."""
    record: list[Record]

    def tutti(self, prefisso: str) -> list[Record]:
        return [r for r in self.record if r.codice.startswith(prefisso)]

    def primo(self, prefisso: str) -> Record | None:
        for r in self.record:
            if r.codice.startswith(prefisso):
                return r
        return None


class Tracciato:
    def __init__(self, percorso: str | Path):
        self.percorso = Path(percorso)
        self.cfg = yaml.safe_load(self.percorso.read_text(encoding="utf-8"))
        self.codifica = self.cfg.get("codifica", "utf-8")
        self.inizio = self.cfg["inizio_documento"]
        self.lung_codice = int(self.cfg.get("lunghezza_codice", 5))
        layouts = self.cfg.get("layout", {}) or {}
        self.definizioni: dict[str, dict] = {}
        for cod, d in (self.cfg.get("record") or {}).items():
            d = dict(d or {})
            campi = dict(layouts.get(d.get("layout"), {}) or {})
            campi.update(d.get("campi") or {})
            d["campi_def"] = campi
            self.definizioni[str(cod)] = d

    # -- ricerca definizione: codice completo, poi prefisso piu' lungo
    def definizione(self, codice: str) -> tuple[str, dict] | tuple[None, None]:
        for n in range(len(codice), 1, -1):
            k = codice[:n]
            if k in self.definizioni:
                return k, self.definizioni[k]
        return None, None

    def leggi_riga(self, riga: str) -> Record:
        codice = riga[: self.lung_codice]
        chiave, d = self.definizione(codice)
        campi = {}
        if d:
            for nome, spec in d["campi_def"].items():
                da, a = int(spec["da"]) - 1, int(spec["a"])
                campi[nome] = converti(riga[da:a], spec.get("tipo", "testo"))
        return Record(
            codice=codice,
            tipo=codice[:2],
            prog=codice[2:5],
            nome=(d or {}).get("nome", "sconosciuto"),
            riga=riga,
            campi=campi,
        )

    def righe(self, percorso: str | Path) -> Iterator[str]:
        with open(percorso, encoding=self.codifica, newline="") as f:
            for riga in f:
                yield riga.rstrip("\r\n")

    def documenti(self, percorso: str | Path) -> Iterator[Documento]:
        corrente: list[Record] | None = None
        for riga in self.righe(percorso):
            if not riga.strip():
                continue
            if riga.startswith(self.inizio):
                if corrente:
                    yield Documento(corrente)
                corrente = []
            if corrente is None:
                continue  # testata del file
            corrente.append(self.leggi_riga(riga))
        if corrente:
            yield Documento(corrente)

    def campi_personali(self) -> dict[str, list[tuple[str, int, int]]]:
        """{chiave record: [(nome campo, da0, a)]} dei campi marcati personale: true."""
        out: dict[str, list] = {}
        for k, d in self.definizioni.items():
            for nome, spec in d["campi_def"].items():
                if spec.get("personale"):
                    out.setdefault(k, []).append((nome, int(spec["da"]) - 1, int(spec["a"])))
        return out
