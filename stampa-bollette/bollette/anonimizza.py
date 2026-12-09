"""Crea un flusso di ESEMPIO anonimizzato a partire da un flusso reale.

- Sostituisce tutti i campi marcati `personale: true` nel tracciato con valori
  inventati della stessa lunghezza (le colonne restano allineate).
- Ogni valore personale trovato viene sostituito anche nelle altre righe della
  stessa bolletta (es. codice servizio ripetuto in SP001/UN001/DS000/15001).
- Gli importi restano quelli reali (non identificano nessuno senza il nome).
Il risultato va comunque controllato a occhio prima di condividerlo.
"""
from __future__ import annotations

import hashlib
import random

from .tracciato import Tracciato

NOMI = ["ROSSI MARIO", "BIANCHI ANNA", "VERDI LUCA", "RUSSO GIULIA", "FERRARI PAOLO", "ESPOSITO SARA",
        "COLOMBO MARCO", "RICCI ELENA", "MARINO DAVIDE", "GRECO CHIARA", "BRUNO LUIGI", "GALLO MARTA"]
VIE = ["VIA DELLE ROSE 1", "VIA ROMA 12", "PIAZZA GARIBALDI 3", "VIA VERDI 45", "VIA MAZZINI 7", "VIA DANTE 21"]
LOCALITA = ["32100 BELLUNO  BL", "32032 FELTRE  BL", "32044 PIEVE DI CADORE  BL", "30100 VENEZIA  VE"]
BANCHE = ["BANCA DI ESEMPIO SPA", "CASSA DI PROVA SPA"]


def _seme(testo: str) -> random.Random:
    return random.Random(int(hashlib.sha256(testo.encode("utf-8")).hexdigest()[:12], 16))


def _finto(campo: str, originale: str) -> str:
    """campo = '<nome record>.<nome campo>', es. 'intestatario_nome.valore'."""
    o = originale.strip()
    if not o:
        return originale
    r = _seme(campo + "|" + o)
    c = campo.lower()
    if len(set(o)) == 1:          # 9999..., 0000...: valori convenzionali, non dati personali
        return originale
    if not any(ch.isalpha() for ch in o):
        nuovo = "".join(str(r.randint(0, 9)) if ch.isdigit() else ch for ch in o)
        return ("0" + nuovo[1:]) if o.startswith("0") else nuovo
    if "iban" in c:
        return "IT00X0000000000000000000000"[: len(o)]
    if "_cf" in c:
        return "XXXXXX00X00X000X" if len(o) == 16 else "0" * len(o)
    if "banca" in c:
        return r.choice(BANCHE)
    if "localita" in c:
        return r.choice(LOCALITA)
    if ".via" in c:
        return r.choice(VIE).rsplit(" ", 1)[0]
    if "indirizzo" in c:
        return r.choice(VIE)
    if "civico" in c:
        return str(r.randint(1, 99))
    if "causale" in c:
        return "LETTURA"
    if "presso" in c:
        return ""
    return r.choice(NOMI)


def anonimizza(tracciato: Tracciato, sorgente: str, destinazione: str, numeri: list[str] | None = None) -> int:
    personali = tracciato.campi_personali()
    scritte = 0
    out_righe: list[str] = []
    testata = []
    for riga in tracciato.righe(sorgente):
        if riga.startswith(tracciato.inizio):
            break
        testata.append(riga)
    out_righe.extend(testata)
    for doc in tracciato.documenti(sorgente):
        num = doc.record[0].campi.get("numero")
        if numeri and num not in numeri:
            continue
        sostituzioni: dict[str, str] = {}
        righe = []
        for rec in doc.record:
            riga = rec.riga
            chiave, defn = tracciato.definizione(rec.codice)
            for nome, da, a in personali.get(chiave, []):
                pezzo = riga[da:a]
                if not pezzo.strip():
                    continue
                if pezzo.strip() in sostituzioni:
                    nuovo = sostituzioni[pezzo.strip()]
                else:
                    nuovo = _finto(f"{defn.get('nome', '')}.{nome}", pezzo)
                    sostituzioni[pezzo.strip()] = nuovo.strip() if not pezzo.strip().isdigit() else nuovo
                # stessa larghezza, allineamento come l'originale
                larg = a - da
                if pezzo.startswith(" ") and pezzo.strip():
                    nuovo_c = nuovo.strip().rjust(larg)[:larg]
                else:
                    nuovo_c = nuovo.strip().ljust(larg)[:larg]
                riga = riga[:da] + nuovo_c + riga[a:]
            righe.append(riga)
        # seconda passata: codici numerici ripetuti altrove (stessa lunghezza)
        for orig, nuovo in sostituzioni.items():
            if orig.isdigit() and len(orig) >= 4 and len(nuovo) == len(orig):
                righe = [r.replace(orig, nuovo) for r in righe]
        out_righe.extend(righe)
        scritte += 1
    with open(destinazione, "w", encoding=tracciato.codifica, newline="") as f:
        for r in out_righe:
            f.write(r + "\r\n")
    return scritte
