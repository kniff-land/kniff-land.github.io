"""Strumenti per il futuro chatbot.

Ogni funzione pubblica di `Strumenti` e' un'azione ben definita che un agente
AI (API Claude con tool use) potra' chiamare. Le descrizioni in formato JSON
Schema sono in STRUMENTI_SCHEMA e si passano cosi' come sono al parametro
`tools` dell'API. Il chatbot modifica SOLO template, testi e impostazioni,
mai il codice Python. Ogni modifica:
  1. salva prima una versione (rollback sempre possibile);
  2. viene provata generando l'HTML di una bolletta;
  3. se la prova fallisce, viene annullata automaticamente.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from .motore import Progetto, leggi_campo
from .versioni import Versioni

# File che il chatbot puo' leggere e modificare (relativi alla cartella del progetto)
MODIFICABILI = (".j2", ".css", ".yaml")
CARTELLE_MODIFICABILI = ("templates",)
FILE_MODIFICABILI = ("config/stampa.yaml", "config/correzioni.yaml")


class ErroreStrumento(Exception):
    pass


class Strumenti:
    def __init__(self, progetto: Progetto, flusso: str | Path):
        self.p = progetto
        self.flusso = str(flusso)
        self.versioni = Versioni(progetto.radice)

    # ------------------------------------------------------------ utilita'
    def _file(self, nome: str) -> Path:
        rel = Path(nome.replace("\\", "/"))
        if rel.is_absolute() or ".." in rel.parts:
            raise ErroreStrumento("percorso non ammesso")
        ok = str(rel.as_posix()) in FILE_MODIFICABILI or (
            rel.parts and rel.parts[0] in CARTELLE_MODIFICABILI and rel.suffix in MODIFICABILI)
        if not ok:
            raise ErroreStrumento(f"file non modificabile: {nome}. Ammessi: {', '.join(FILE_MODIFICABILI)} e i file dentro templates/")
        return self.p.radice / rel

    def _prova(self):
        """Ricarica la configurazione e genera l'HTML della prima bolletta."""
        self.p.ricarica()
        bollette = self.p.bollette(self.flusso)
        if bollette:
            self.p.renderer.html(bollette[0])

    def _modifica_sicura(self, percorso: Path, nuovo_testo: str, descrizione: str) -> dict:
        vecchio = percorso.read_text(encoding="utf-8") if percorso.exists() else None
        versione = self.versioni.salva(f"prima di: {descrizione}", "chatbot")
        percorso.write_text(nuovo_testo, encoding="utf-8")
        try:
            if percorso.suffix == ".yaml":
                yaml.safe_load(nuovo_testo)
            self._prova()
        except Exception as e:
            if vecchio is None:
                percorso.unlink()
            else:
                percorso.write_text(vecchio, encoding="utf-8")
            self.p.ricarica()
            raise ErroreStrumento(f"modifica annullata, il template non funziona piu': {e}") from e
        return {"esito": "ok", "file": str(percorso.relative_to(self.p.radice)), "versione_precedente": versione["id"]}

    # ------------------------------------------------------------ lettura
    def elenca_bollette(self, filtro: dict | None = None, limite: int = 50) -> list[dict]:
        out = []
        for b in self.p.seleziona(self.p.bollette(self.flusso), filtro or {}):
            out.append({"numero": b["numero"], "intestatario": b["intestatario"]["nome"],
                        "importo": str(b["pagamento"]["importo"]), "pagamento": b["pagamento"]["tipo"],
                        "rete": b["fornitura"]["codice_rete"]})
        return out[:limite]

    def dati_bolletta(self, numero: str, campo: str | None = None):
        for b in self.p.bollette(self.flusso):
            if b["numero"] == numero:
                return json.loads(json.dumps(leggi_campo(b, campo) if campo else b, default=str))
        raise ErroreStrumento(f"bolletta {numero} non trovata")

    def leggi_file(self, nome: str) -> str:
        return self._file(nome).read_text(encoding="utf-8")

    def descrivi_tracciato(self) -> dict:
        out = {}
        for k, d in self.p.tracciato.definizioni.items():
            out[k] = {"nome": d.get("nome"), "certezza": d.get("certezza", ""),
                      "campi": {n: {kk: v for kk, v in s.items() if kk in ("da", "a", "tipo", "certezza", "nota")}
                                for n, s in d["campi_def"].items()}}
        return out

    # ------------------------------------------------------------ anteprima / stampa
    def anteprima(self, numero: str, formato: str = "pdf") -> dict:
        return {"file": self.p.anteprima(self.flusso, numero, formato)}

    def genera(self, modalita: str | None = None, raggruppa_per: str | None = None,
               filtro: dict | None = None, numeri: list[str] | None = None) -> dict:
        return self.p.genera(self.flusso, modalita=modalita, raggruppa_per=raggruppa_per,
                             filtro=filtro, numeri=numeri)

    # ------------------------------------------------------------ modifiche
    def modifica_template(self, file: str, cerca: str, sostituisci: str, descrizione: str = "") -> dict:
        percorso = self._file(file)
        testo = percorso.read_text(encoding="utf-8")
        n = testo.count(cerca)
        if n != 1:
            raise ErroreStrumento(f"il testo da cercare compare {n} volte in {file}: deve comparire esattamente 1 volta")
        return self._modifica_sicura(percorso, testo.replace(cerca, sostituisci),
                                     descrizione or f"modifica {file}")

    def imposta_testo(self, chiave: str, valore: str, template: str | None = None) -> dict:
        """chiave a punti nel file testi.yaml, es. 'pagina1.precedenti_pagate'."""
        cartella = template or self.p.impostazioni["template"]
        percorso = self._file(f"{cartella}/testi.yaml")
        dati = yaml.safe_load(percorso.read_text(encoding="utf-8"))
        self._imposta(dati, chiave, valore)
        return self._modifica_sicura(percorso, yaml.safe_dump(dati, allow_unicode=True, sort_keys=False, width=120),
                                     f"testo {chiave}")

    def imposta_stampa(self, chiave: str, valore) -> dict:
        """Cambia un'impostazione di config/stampa.yaml (modalita, raggruppa_per, ordina_per, filtro, ...)."""
        consentite = {"modalita", "raggruppa_per", "ordina_per", "filtro", "nome_file_unico", "nome_file_singolo",
                      "nome_file_gruppo", "fronte_retro", "stampa_bollettino", "motore_pdf", "cartella_output",
                      "template", "lavorazione", "browser"}
        if chiave not in consentite:
            raise ErroreStrumento(f"impostazione non modificabile: {chiave}. Ammesse: {sorted(consentite)}")
        if chiave == "modalita" and valore not in ("unico", "singolo", "gruppi"):
            raise ErroreStrumento("modalita deve essere unico, singolo o gruppi")
        percorso = self._file("config/stampa.yaml")
        testo = percorso.read_text(encoding="utf-8")
        dati = yaml.safe_load(testo)
        dati[chiave] = valore
        return self._modifica_sicura(percorso, yaml.safe_dump(dati, allow_unicode=True, sort_keys=False),
                                     f"impostazione {chiave} = {valore}")

    def correggi_dato(self, bolletta: str, campo: str, valore, nota: str = "") -> dict:
        """Corregge un dato stampato (il flusso originale non viene toccato)."""
        b = self.p.bollette(self.flusso)
        if bolletta != "*" and not any(x["numero"] == bolletta for x in b):
            raise ErroreStrumento(f"bolletta {bolletta} non trovata")
        if b and leggi_campo(b[0], campo.rsplit(".", 1)[0] if "." in campo else campo) is None:
            raise ErroreStrumento(f"campo inesistente: {campo}")
        percorso = self._file("config/correzioni.yaml")
        dati = yaml.safe_load(percorso.read_text(encoding="utf-8")) or {}
        elenco = dati.get("correzioni") or []
        elenco.append({"bolletta": bolletta, "campo": campo, "valore": valore, "nota": nota})
        dati["correzioni"] = elenco
        return self._modifica_sicura(percorso, yaml.safe_dump(dati, allow_unicode=True, sort_keys=False),
                                     f"correzione {campo} bolletta {bolletta}")

    # ------------------------------------------------------------ versioni
    def elenca_versioni(self) -> list[dict]:
        return self.versioni.elenco()

    def salva_versione(self, descrizione: str) -> dict:
        return self.versioni.salva(descrizione, "utente")

    def ripristina_versione(self, id: str) -> dict:
        r = self.versioni.ripristina(id)
        self.p.ricarica()
        return r

    # ------------------------------------------------------------ dispatcher
    def esegui(self, nome: str, argomenti: dict | None = None):
        """Punto unico di chiamata per il chatbot: esegui('anteprima', {'numero': '05058713'})."""
        if nome not in {s["name"] for s in STRUMENTI_SCHEMA}:
            raise ErroreStrumento(f"strumento sconosciuto: {nome}")
        return getattr(self, nome)(**(argomenti or {}))

    @staticmethod
    def _imposta(dati: dict, chiave: str, valore):
        parti = chiave.split(".")
        d = dati
        for p in parti[:-1]:
            if p not in d or not isinstance(d[p], dict):
                raise ErroreStrumento(f"chiave inesistente: {chiave}")
            d = d[p]
        if parti[-1] not in d:
            raise ErroreStrumento(f"chiave inesistente: {chiave}")
        d[parti[-1]] = valore


def _s(nome, descrizione, proprieta=None, obbligatori=None):
    return {"name": nome, "description": descrizione,
            "input_schema": {"type": "object", "properties": proprieta or {}, "required": obbligatori or []}}


_FILTRO = {"type": "object", "description": "Coppie campo: valore, es. {\"pagamento.tipo\": \"bollettino\"}"}

STRUMENTI_SCHEMA = [
    _s("elenca_bollette", "Elenca le bollette del flusso corrente (numero, intestatario, importo, tipo pagamento).",
       {"filtro": _FILTRO, "limite": {"type": "integer"}}),
    _s("dati_bolletta", "Restituisce il modello dati di una bolletta (tutti i campi usati dal template) o di un solo campo.",
       {"numero": {"type": "string"}, "campo": {"type": "string", "description": "es. fornitura.pdr"}}, ["numero"]),
    _s("leggi_file", "Legge un file del template o della configurazione (es. templates/bolletta_gpl/style.css).",
       {"nome": {"type": "string"}}, ["nome"]),
    _s("descrivi_tracciato", "Descrive il tracciato del flusso: record, campi, posizioni e grado di certezza."),
    _s("anteprima", "Genera l'anteprima di una singola bolletta.",
       {"numero": {"type": "string"}, "formato": {"type": "string", "enum": ["pdf", "html"]}}, ["numero"]),
    _s("genera", "Genera i PDF delle bollette secondo le impostazioni (eventualmente sovrascritte qui).",
       {"modalita": {"type": "string", "enum": ["unico", "singolo", "gruppi"]},
        "raggruppa_per": {"type": "string"}, "filtro": _FILTRO,
        "numeri": {"type": "array", "items": {"type": "string"}}}),
    _s("modifica_template", "Sostituisce un pezzo di testo in un file del template (HTML .j2, CSS, testi .yaml). "
       "Il testo da cercare deve comparire una sola volta. Salva una versione prima e annulla se il template si rompe.",
       {"file": {"type": "string"}, "cerca": {"type": "string"}, "sostituisci": {"type": "string"},
        "descrizione": {"type": "string"}}, ["file", "cerca", "sostituisci"]),
    _s("imposta_testo", "Cambia un testo fisso della bolletta (file testi.yaml), es. chiave 'pagina1.precedenti_pagate'.",
       {"chiave": {"type": "string"}, "valore": {"type": "string"}}, ["chiave", "valore"]),
    _s("imposta_stampa", "Cambia un'impostazione di stampa: modalita (unico/singolo/gruppi), raggruppa_per, ordina_per, filtro, nomi file, fronte_retro, stampa_bollettino.",
       {"chiave": {"type": "string"}, "valore": {}}, ["chiave", "valore"]),
    _s("correggi_dato", "Corregge un dato stampato su una bolletta (o su tutte con '*') senza toccare il flusso originale.",
       {"bolletta": {"type": "string"}, "campo": {"type": "string"}, "valore": {}, "nota": {"type": "string"}},
       ["bolletta", "campo", "valore"]),
    _s("elenca_versioni", "Elenca le versioni salvate di template e configurazione."),
    _s("salva_versione", "Salva una versione di template e configurazione.", {"descrizione": {"type": "string"}}, ["descrizione"]),
    _s("ripristina_versione", "Riporta template e configurazione a una versione precedente (rollback).",
       {"id": {"type": "string"}}, ["id"]),
]
