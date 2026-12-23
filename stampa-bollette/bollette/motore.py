"""Il motore di stampa: legge il flusso, applica correzioni, filtri,
ordinamento e raggruppamento, e produce i PDF."""
from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import yaml

from .modello import costruisci
from .render import Renderer, conta_pagine, crea_motore, unisci_pdf
from .tracciato import Tracciato

RADICE = Path(__file__).resolve().parent.parent


def leggi_campo(dati: dict, percorso: str):
    """leggi_campo(b, 'recapito.localita')"""
    v = dati
    for parte in percorso.split("."):
        if isinstance(v, dict):
            v = v.get(parte)
        elif isinstance(v, list) and parte.isdigit():
            v = v[int(parte)] if int(parte) < len(v) else None
        else:
            return None
    return v


def scrivi_campo(dati: dict, percorso: str, valore):
    parti = percorso.split(".")
    v = dati
    for parte in parti[:-1]:
        if parte not in v or not isinstance(v[parte], dict):
            raise KeyError(f"campo inesistente: {percorso}")
        v = v[parte]
    if parti[-1] not in v:
        raise KeyError(f"campo inesistente: {percorso}")
    v[parti[-1]] = valore


def nome_sicuro(t: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(t)).strip("_") or "vuoto"


class Progetto:
    """Raccoglie configurazione, tracciato e template di una cartella di lavoro."""

    def __init__(self, radice: str | Path = RADICE):
        self.radice = Path(radice).resolve()
        self.ricarica()

    def percorso(self, p: str | Path) -> Path:
        p = Path(p)
        return p if p.is_absolute() else self.radice / p

    def ricarica(self):
        self.impostazioni = yaml.safe_load(self.percorso("config/stampa.yaml").read_text(encoding="utf-8")) or {}
        self.tracciato = Tracciato(self.percorso(self.impostazioni["tracciato"]))
        self.renderer = Renderer(self.percorso(self.impostazioni["template"]), self.impostazioni)

    # ------------------------------------------------------------ dati
    def correzioni(self) -> list[dict]:
        p = self.percorso(self.impostazioni.get("correzioni", "config/correzioni.yaml"))
        if not p.exists():
            return []
        return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("correzioni") or []

    def bollette(self, flusso: str | Path) -> list[dict]:
        correzioni = self.correzioni()
        out = []
        for doc in self.tracciato.documenti(flusso):
            b = costruisci(doc)
            for c in correzioni:
                if str(c.get("bolletta")) in ("*", b["numero"]):
                    scrivi_campo(b, c["campo"], c["valore"])
            out.append(b)
        return out

    def seleziona(self, bollette: list[dict], filtro: dict | None = None, numeri: list[str] | None = None) -> list[dict]:
        filtro = filtro if filtro is not None else (self.impostazioni.get("filtro") or {})
        sel = []
        for b in bollette:
            if numeri and b["numero"] not in numeri:
                continue
            if all(str(leggi_campo(b, k)) == str(v) for k, v in filtro.items()):
                sel.append(b)
        chiavi = self.impostazioni.get("ordina_per") or ["numero"]
        sel.sort(key=lambda b: tuple(str(leggi_campo(b, k) or "") for k in chiavi))
        return sel

    # ------------------------------------------------------------ stampa
    def genera(self, flusso: str | Path, modalita: str | None = None, raggruppa_per: str | None = None,
               numeri: list[str] | None = None, filtro: dict | None = None,
               cartella_output: str | Path | None = None, avanzamento=None) -> dict:
        imp = self.impostazioni
        modalita = modalita or imp.get("modalita", "unico")
        raggruppa_per = raggruppa_per or imp.get("raggruppa_per") or "pagamento.tipo"
        nome_flusso = Path(flusso).name
        out_dir = self.percorso(cartella_output or imp.get("cartella_output", "output"))
        out_dir.mkdir(parents=True, exist_ok=True)

        bollette = self.seleziona(self.bollette(flusso), filtro, numeri)
        if not bollette:
            return {"file": [], "bollette": 0, "messaggio": "nessuna bolletta selezionata"}

        gruppi: dict[str, list[dict]] = defaultdict(list)
        if modalita == "gruppi":
            for b in bollette:
                gruppi[str(leggi_campo(b, raggruppa_per) or "senza_valore")].append(b)
        elif modalita == "singolo":
            for b in bollette:
                gruppi[b["numero"]].append(b)
        else:
            gruppi["TOT"] = bollette

        inizio = time.time()
        motore = crea_motore(imp.get("motore_pdf", "browser"), imp.get("chromium"), imp.get("browser"))
        file_prodotti, pagine_per_bolletta = [], {}
        try:
            n = 0
            for chiave, elenco in gruppi.items():
                htmls = []
                for b in elenco:
                    n += 1
                    htmls.append(self.renderer.html(b, sequenza=n, nome_flusso=nome_flusso))
                gia = n - len(elenco)
                if hasattr(motore, "pdf_molti"):
                    parti = motore.pdf_molti(htmls, int(imp.get("lavoratori", 4)),
                                             (lambda k: avanzamento(gia + k, len(bollette), "")) if avanzamento else None)
                else:
                    parti = []
                    for k, html in enumerate(htmls, 1):
                        parti.append(motore.pdf(html))
                        if avanzamento:
                            avanzamento(gia + k, len(bollette), elenco[k - 1]["numero"])
                for b, pdf in zip(elenco, parti):
                    pagine_per_bolletta[b["numero"]] = conta_pagine(pdf)
                campi = {"flusso": nome_flusso, "gruppo": nome_sicuro(chiave),
                         "numero": elenco[0]["numero"], "cod_servizio": elenco[0]["cod_servizio"]}
                schema = {"unico": "nome_file_unico", "singolo": "nome_file_singolo"}.get(modalita, "nome_file_gruppo")
                nome = imp.get(schema, "{flusso}_{gruppo}.pdf").format(**campi)
                dest = out_dir / nome_sicuro(nome)
                dest.write_bytes(unisci_pdf(parti, imp.get("fronte_retro", False)))
                file_prodotti.append(str(dest))
        finally:
            motore.chiudi()

        report = self.report(bollette, pagine_per_bolletta, nome_flusso)
        report["file"] = file_prodotti
        report["secondi"] = round(time.time() - inizio, 1)
        rp = out_dir / nome_sicuro(f"{nome_flusso}_REPORT.json")
        rp.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        report["report"] = str(rp)
        return report

    def report(self, bollette: list[dict], pagine: dict, nome_flusso: str) -> dict:
        fr = self.impostazioni.get("fronte_retro", False)
        fogli = Counter()
        for num, p in pagine.items():
            fogli[(p + 1) // 2 if fr else p] += 1
        return {
            "flusso": nome_flusso,
            "creato": datetime.now().isoformat(timespec="seconds"),
            "bollette": len(bollette),
            "per_tipo_pagamento": dict(Counter(b["pagamento"]["tipo"] for b in bollette)),
            "per_tipo_bollettazione": dict(Counter(b["tipo_bollettazione"] for b in bollette)),
            "con_insoluti": sum(1 for b in bollette if b["precedenti"]["esito"] == "DI"),
            "totale_da_pagare": str(sum((b["pagamento"]["importo"] or 0) for b in bollette)),
            "pagine_totali": sum(pagine.values()),
            "buste_per_numero_fogli" if fr else "bollette_per_numero_pagine": {str(k): v for k, v in sorted(fogli.items())},
        }

    def anteprima(self, flusso: str | Path, numero: str, formato: str = "pdf",
                  cartella_output: str | Path | None = None) -> str:
        """Produce l'anteprima di una sola bolletta (pdf oppure html)."""
        bollette = [b for b in self.bollette(flusso) if b["numero"] == numero]
        if not bollette:
            raise ValueError(f"bolletta {numero} non trovata nel flusso")
        out_dir = self.percorso(cartella_output or self.impostazioni.get("cartella_output", "output")) / "anteprime"
        out_dir.mkdir(parents=True, exist_ok=True)
        html = self.renderer.html(bollette[0], sequenza=1, nome_flusso=Path(flusso).name)
        if formato == "html":
            dest = out_dir / f"anteprima_{numero}.html"
            dest.write_text(html, encoding="utf-8")
            return str(dest)
        motore = crea_motore(self.impostazioni.get("motore_pdf", "browser"), self.impostazioni.get("chromium"), self.impostazioni.get("browser"))
        try:
            pdf = motore.pdf(html)
        finally:
            motore.chiudi()
        dest = out_dir / f"anteprima_{numero}.pdf"
        dest.write_bytes(pdf)
        return str(dest)
