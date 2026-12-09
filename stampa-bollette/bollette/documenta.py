"""Genera la documentazione leggibile (Markdown) del tracciato YAML."""
from __future__ import annotations

from .tracciato import Tracciato


def tracciato_markdown(t: Tracciato) -> str:
    c = t.cfg
    righe = [f"# Tracciato {c.get('nome')}", "", c.get("descrizione", ""), "",
             f"Codifica: `{t.codifica}` · ogni bolletta inizia con il record `{t.inizio}`.",
             "Colonne contate da 1, estremi inclusi. Generato da `config/tracciato_*.yaml` "
             "(`python -m bollette documenta`): non modificare a mano.", "",
             "Legenda certezza: **certo** = verificato sul PDF di riferimento; *probabile* = coerente ma "
             "verificato in parte; ⚠ incerto = significato da confermare.", ""]
    incerti = []
    for k, d in t.definizioni.items():
        cert = d.get("certezza", "")
        titolo = f"## `{k}` {d.get('nome', '')}"
        if d.get("layout"):
            titolo += f" (layout `{d['layout']}`)"
        righe += [titolo, ""]
        if d.get("descrizione"):
            righe += [d["descrizione"], ""]
        if d.get("nota"):
            righe += [f"Nota: {d['nota']}", ""]
        if cert == "incerto":
            incerti.append(f"record `{k}` ({d.get('nome', '')}): {d.get('nota', 'significato sconosciuto')}")
        campi = d["campi_def"] if not d.get("layout") else (d.get("campi") or {})
        if campi:
            righe += ["| campo | da | a | tipo | certezza | personale | nota |", "|---|---|---|---|---|---|---|"]
            for n, s in campi.items():
                cc = s.get("certezza", "")
                if cc == "incerto":
                    incerti.append(f"`{k}.{n}` (col. {s['da']}-{s['a']}): {s.get('nota', '')}")
                lab = {"certo": "**certo**", "probabile": "*probabile*", "incerto": "⚠ incerto"}.get(cc, cc)
                righe.append(f"| {n} | {s['da']} | {s['a']} | {s.get('tipo', '')} | {lab} | "
                             f"{'sì' if s.get('personale') else ''} | {s.get('nota', '')} |")
            righe.append("")
        elif cert:
            righe += [f"Certezza: {cert}", ""]
    for nome, campi in (c.get("layout") or {}).items():
        righe += [f"## Layout condiviso `{nome}`", "", "| campo | da | a | tipo | certezza | nota |", "|---|---|---|---|---|---|"]
        for n, s in campi.items():
            righe.append(f"| {n} | {s['da']} | {s['a']} | {s.get('tipo', '')} | {s.get('certezza', '')} | {s.get('nota', '')} |")
        righe.append("")
    righe += ["## Elenco dei punti incerti da confermare con il fornitore del flusso", ""]
    righe += [f"- {x}" for x in incerti]
    return "\n".join(righe) + "\n"
