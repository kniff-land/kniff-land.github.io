"""Confronto automatico con un PDF di riferimento (prodotto dal sistema attuale).

Per ogni bolletta controlla che i valori letti dal flusso compaiano nel testo
delle pagine della stessa bolletta nel PDF di riferimento. Serve a verificare
la mappatura del tracciato (Fase 0) senza guardare a mano centinaia di pagine.
"""
from __future__ import annotations

import re
from collections import Counter

from .render import decimali, euro, intero, migliaia


def _pagine_per_bolletta(pdf_path: str) -> dict[str, str]:
    from pypdf import PdfReader
    out: dict[str, list[str]] = {}
    corrente = None
    for pg in PdfReader(pdf_path).pages:
        t = pg.extract_text() or ""
        m = re.search(r"N\.\s*(\d{8})\s*del", t)
        if m and "COD. SERVIZIO" in t:
            corrente = m.group(1)
            out[corrente] = []
        if corrente:
            out[corrente].append(t)
    return {k: re.sub(r"\s+", " ", " ".join(v)) for k, v in out.items()}


def controlli(b: dict) -> dict[str, str]:
    """Valori attesi nel PDF: {nome controllo: testo}."""
    c = {
        "cod_servizio": b["cod_servizio"],
        "intestatario": b["intestatario"]["nome"],
        "cf_piva": b["intestatario"]["cf_piva"],
        "periodo": b["periodo"],
        "data_emissione": b["data_emissione"],
        "tipo_bollettazione": b["tipo_bollettazione"],
        "matricola": b["fornitura"]["matricola"],
        "tipologia_contatore": b["fornitura"]["tipologia_contatore"],
        "pcs": b["fornitura"]["pcs"],
        "coeff_c": b["fornitura"]["coeff_c"],
        "consumo_annuo": decimali(b["fornitura"]["consumo_annuo"], 2) + " Smc",
        "pdr": b["fornitura"]["pdr"],
        "codice_rete": b["fornitura"]["codice_rete"],
        "data_inizio": b["fornitura"]["data_inizio"],
        "progressivo_prima": migliaia(b["consumi"]["progressivo_prima"]) + " Smc",
        "progressivo_dopo": migliaia(b["consumi"]["progressivo_dopo"]) + " Smc",
        "costo_medio_bolletta": euro(b["consumi"]["costo_medio_bolletta"]) + " €",
        "costo_medio_materia": euro(b["consumi"]["costo_medio_materia"]) + " €",
        "consumi_rilevati": intero(b["consumi"]["rilevati"]) + " MC",
        "consumi_fatturati": intero(b["consumi"]["fatturati"]) + " SMC",
        "importo": euro(b["pagamento"]["importo"]),
        "scadenza": b["pagamento"]["scadenza"],
        "totale_bolletta": euro(b["totale_bolletta"]),
        "totale_da_pagare": euro(b["totale_da_pagare"]) + " €",
    }
    if b["fornitura"]["categoria"]:
        c["categoria"] = b["fornitura"]["categoria"].split()[0]
    if b["pagamento"]["banca"] and b["pagamento"]["tipo"] == "addebito":
        c["banca"] = b["pagamento"]["banca"].split()[0]
    for i, l in enumerate(b["letture"]):
        c[f"lettura_{i+1}"] = f"{l['data']} {intero(l['lettura'])} MC"
    for s in b["sintesi"]:
        if s["codice"] not in ("T000", "B000"):
            c[f"sintesi_{s['codice']}"] = euro(s["importo"]) + " €"
    if b["precedenti"]["esito"] == "DI":
        c["insoluti"] = euro(b["precedenti"]["totale_insoluti"])
    righe = 0
    for area in b["dettaglio"]:
        for g in area["gruppi"]:
            for r in g["righe"]:
                if r["importo"] is not None:
                    righe += 1
                    c[f"dettaglio_{righe}"] = euro(r["importo"])
    if b["pagamento"]["bollettino"]["presente"]:
        c["bollettino_codice"] = b["pagamento"]["bollettino"]["codice_cliente"]
    return c


def confronta(bollette: list[dict], pdf_path: str) -> dict:
    rif = _pagine_per_bolletta(pdf_path)
    esiti = Counter()
    errori: dict[str, list] = {}
    mancanti = []
    for b in bollette:
        testo = rif.get(b["numero"])
        if testo is None:
            mancanti.append(b["numero"])
            continue
        for nome, valore in controlli(b).items():
            chiave = re.sub(r"_\d+$", "", nome)
            v = re.sub(r"\s+", " ", str(valore)).strip()
            if not v:
                continue
            if v in testo:
                esiti[(chiave, "ok")] += 1
            else:
                esiti[(chiave, "ko")] += 1
                errori.setdefault(chiave, []).append((b["numero"], v))
    campi = sorted({k for k, _ in esiti})
    return {
        "bollette_confrontate": len(bollette) - len(mancanti),
        "non_trovate_nel_pdf": mancanti,
        "per_campo": {k: {"ok": esiti[(k, "ok")], "ko": esiti[(k, "ko")]} for k in campi},
        "esempi_errori": {k: v[:5] for k, v in errori.items()},
    }
