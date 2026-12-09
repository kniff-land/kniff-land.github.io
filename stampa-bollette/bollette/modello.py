"""Trasforma i record di una bolletta in un modello dati (dizionario)
usato dal template. Il template legge SOLO questo modello: per sapere quali
dati sono disponibili si puo' usare `bollette dati --numero ...`.
"""
from __future__ import annotations

import re
from decimal import Decimal

from .tracciato import Documento, Record


def spazi(t: str | None) -> str:
    """Comprime gli spazi multipli: 'BOLOGNA  BO' -> 'BOLOGNA BO'."""
    return re.sub(r"\s+", " ", t or "").strip()


def _v(doc: Documento, codice: str, campo: str = "valore", default=""):
    r = doc.primo(codice)
    if not r:
        return default
    v = r.campi.get(campo)
    return default if v in (None, "") else v


def _riga_dettaglio(r: Record) -> dict:
    c = r.campi
    if r.tipo == "NV":
        descr = spazi(c.get("descrizione_nv"))
    elif r.tipo == "DM":
        descr = spazi(c.get("testo"))[5:]  # toglie il codice voce (es. 3100)
    elif r.tipo in ("AR", "BO"):
        descr = spazi(c.get("testo"))
    else:
        descr = spazi(c.get("descrizione"))
    periodo = c.get("periodo") if re.match(r"\d\d/\d\d/\d{4}-", c.get("periodo") or "") else ""
    return {
        "tipo": r.tipo,
        "periodo": periodo,
        "descrizione": descr,
        "tempo": spazi(c.get("tempo")),
        "unita": c.get("um_prezzo") or "",
        "prezzo": c.get("prezzo") or "",
        "quantita": c.get("quantita"),
        "importo": c.get("importo"),
        "iva": c.get("iva") or "",
    }


def _dettaglio(doc: Documento) -> list[dict]:
    """Costruisce le sezioni del DETTAGLIO BOLLETTA.

    Struttura: area (A) -> raggruppamento (R) -> righe. Le voci (V) non sono
    stampate nel modello di riferimento. Le righe TS (totali con ricalcoli)
    non sono stampate.
    """
    aree: list[dict] = []
    area = None
    gruppo = None
    for r in doc.record:
        t = r.tipo
        if t == "TI":
            liv = (r["livello"] or " ")[0]
            sotto = r["sottotipo"]
            testo = spazi(r["testo"])
            if liv == "A":
                if sotto == "":
                    area = {"titolo": testo, "importi": [], "gruppi": []}
                    aree.append(area)
                    gruppo = None
                elif sotto == "TE" and area is not None:
                    area["importi"].append({"importo": r["importo"], "iva": r["iva"]})
            elif liv == "R" and area is not None:
                if sotto == "":
                    gruppo = {"titolo": testo, "importi": [], "righe": []}
                    area["gruppi"].append(gruppo)
                elif sotto == "TE" and gruppo is not None:
                    gruppo["importi"].append({"importo": r["importo"], "iva": r["iva"]})
        elif t in ("NV", "VA", "AR", "DO", "DM", "AA", "AZ", "AI", "BO") and gruppo is not None:
            gruppo["righe"].append(_riga_dettaglio(r))
        elif t == "RM" and gruppo is not None:
            gruppo["righe"].append({"tipo": "RM", "descrizione": f"Fattura n. {r['numero']} anno {r['anno']}",
                                    "periodo": "", "tempo": "", "unita": "", "prezzo": "", "quantita": None,
                                    "importo": None, "iva": ""})
        elif t == "TM" and gruppo is not None:
            gruppo["righe"].append({"tipo": "TM", "periodo": r["periodo"],
                                    "descrizione": f"tasso {r['tasso']}% su {r['base']}",
                                    "tempo": "", "unita": "", "prezzo": "", "quantita": None,
                                    "importo": r["interessi"], "iva": ""})
    return aree


def costruisci(doc: Documento) -> dict:
    t = doc.primo("01001")
    pag = doc.primo("05001")
    modalita = (pag["modalita"] if pag else "") or ""
    banca = spazi(_v(doc, "05002"))
    bollettino = doc.primo("15001")
    ocr = bollettino["ocr_codice"] if bollettino else ""
    ha_bollettino = bool(ocr) and set(ocr) != {"9"}

    if modalita == "AS":
        tipo_pagamento = "nulla_da_pagare"
    elif modalita == "BP" and banca:
        tipo_pagamento = "addebito"
    elif ha_bollettino:
        tipo_pagamento = "bollettino"
    else:
        tipo_pagamento = "altro"

    letture = []
    rec29 = doc.tutti("29")
    for i, r in enumerate(rec29):
        letture.append({
            "etichetta": "Ultima Lettura" if i == len(rec29) - 1 else "Lettura Precedente",
            "tipo": (r["tipo"] or "").upper(),
            "data": r["data"],
            "lettura": r["lettura"],
        })

    insoluti = []
    esito = ""
    totale_insoluti = None
    for r in doc.tutti("14"):
        if r.codice == "14001":
            esito = r["esito"] or ""
        if r.codice == "14999":
            totale_insoluti = r["totale"]
        elif esito == "DI" and r["fattura"]:
            insoluti.append({"fattura": spazi(r["fattura"]).replace("/ ", "/"), "data": r["data"], "importo": r["importo"]})

    sintesi = [
        {"codice": r["livello"], "descrizione": spazi(r["descrizione"]), "importo": r["importo"]}
        for r in doc.tutti("SI")
    ]

    iva = []
    for r in doc.tutti("IV"):
        testo = spazi(r["testo"])
        if "IVA %" in testo:      # IV001: totale complessivo, non stampato
            continue
        iva.append({"descrizione": testo.replace("€ ", "€ "), "importo": r["importo"]})

    storico = []
    for r in doc.tutti("CS"):
        if r.codice == "CS001":
            continue
        storico.append({"mese": r["mese"], "dal": r["dal"], "al": r["al"], "consumo": r["consumo"] or Decimal(0)})
    cs1 = doc.primo("CS001")

    se = doc.primo("SE")
    titolo_sezione = spazi(se["titolo"]) if se else ""
    tipo_bollettazione = titolo_sezione.replace("DETTAGLIO PERIODO A", "").strip() or ""

    ub = doc.primo("UC001")
    ind_fornitura = spazi(f"{ub['via']} {ub['civico']}") if ub else ""
    loc_fornitura = spazi(ub["localita"]) if ub else ""

    tb = doc.primo("TB")
    tp = doc.primo("TP")
    un = doc.primo("UN000")

    return {
        "numero": t["numero"],
        "tipo_bolletta": t["tipo_bolletta"],
        "data_emissione": t["data_emissione"],
        "periodo": spazi(t["periodo"]),
        "periodo_dal": t["periodo_dal"],
        "periodo_al": t["periodo_al"],
        "tipo_bollettazione": tipo_bollettazione,
        "cod_servizio": _v(doc, "02001", "cod_servizio"),
        "cod_anagrafico": _v(doc, "02001", "cod_anagrafico"),
        "intestatario": {
            "nome": spazi(_v(doc, "02002")),
            "indirizzo": spazi(_v(doc, "02003")),
            "localita": spazi(_v(doc, "02004")),
            "cf_piva": spazi(_v(doc, "02005")),
        },
        "recapito": {
            "nome": spazi(_v(doc, "03001")),
            "presso": spazi(_v(doc, "03002")),
            "indirizzo": spazi(_v(doc, "03003")),
            "localita": spazi(_v(doc, "03004")),
            "nazione": _v(doc, "03004", "nazione"),
        },
        "fornitura": {
            "indirizzo": ind_fornitura,
            "localita": loc_fornitura,
            "provincia": _v(doc, "04002", "provincia"),
            "matricola": _v(doc, "08001", "matricola"),
            "tipologia_contatore": spazi(_v(doc, "MC001", "tipologia")),
            "pcs": _v(doc, "08001", "pcs"),
            "coeff_c": _v(doc, "08002", "coeff_c"),
            "consumo_annuo": _v(doc, "BC001", "valore", None),
            "pdr": _v(doc, "08003", "pdr"),
            "codice_rete": spazi(_v(doc, "08003", "codice_rete")),
            "categoria": spazi(_v(doc, "08009", "categoria")),
            "uso": spazi(_v(doc, "04003", "uso")),
            "data_inizio": _v(doc, "04007", "data_inizio"),
            "cod_contratto": _v(doc, "04007", "cod_contratto"),
        },
        "consumi": {
            "progressivo_prima": _v(doc, "08005", "prima", None),
            "progressivo_dopo": _v(doc, "08005", "dopo", None),
            "rilevati": _v(doc, "09001", "consumo_rilevato", None),
            "fatturati": _v(doc, "09003", "smc", None),
            "gia_addebitati": _v(doc, "09001", "gia_addebitato", Decimal(0)),
            "costo_medio_bolletta": un["costo_medio_bolletta"] if un else None,
            "costo_medio_materia": un["costo_medio_materia"] if un else None,
            "anno_precedente": cs1["anno"] if cs1 else "",
            "storico_dal": cs1["dal"] if cs1 else "",
            "storico_al": cs1["al"] if cs1 else "",
            "storico": storico,
        },
        "letture": letture,
        "pagamento": {
            "tipo": tipo_pagamento,          # addebito | bollettino | nulla_da_pagare | altro
            "modalita": modalita,
            "importo": pag["importo"] if pag else None,
            "scadenza": pag["scadenza"] if pag else "",
            "banca": banca,
            "iban": _v(doc, "05003"),
            "bollettino": {
                "presente": ha_bollettino,
                "codice_cliente": ocr,
                "conto": (bollettino["ocr_conto"] or "").lstrip("0") if bollettino else "",
                "importo": bollettino["importo"] if bollettino else None,
                "scadenza": bollettino["scadenza"] if bollettino else "",
                "riga_ocr": (bollettino.riga[32:77].strip() if bollettino else ""),
            },
        },
        "precedenti": {
            "esito": esito,                  # PR = pagate, DI = insoluti
            "insoluti": insoluti,
            "totale_insoluti": totale_insoluti,
        },
        "sintesi": sintesi,
        "sezione": titolo_sezione,
        "dettaglio": _dettaglio(doc),
        "iva": iva,
        "totale_bolletta": tb["importo"] if tb else None,
        "totale_da_pagare": tp["importo"] if tp else None,
    }
