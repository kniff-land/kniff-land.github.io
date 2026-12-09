"""Comandi da riga di comando.  Esempi:

  python -m bollette elenca     --flusso esempi\\FAT_GPL_ESEMPIO
  python -m bollette anteprima  --flusso esempi\\FAT_GPL_ESEMPIO --numero 05058713
  python -m bollette genera     --flusso esempi\\FAT_GPL_ESEMPIO
  python -m bollette genera     --flusso ... --modalita gruppi --raggruppa-per pagamento.tipo
  python -m bollette versioni
"""
from __future__ import annotations

import argparse
import json
import sys

from .motore import Progetto
from .strumenti import STRUMENTI_SCHEMA, Strumenti


def _stampa(x):
    print(json.dumps(x, indent=2, ensure_ascii=False, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bollette", description="Programma di stampa bollette da flusso (kniff.ai)")
    ap.add_argument("--cartella", default=None, help="cartella del progetto (predefinita: quella del programma)")
    sub = ap.add_subparsers(dest="comando", required=True)

    def con_flusso(nome, aiuto):
        s = sub.add_parser(nome, help=aiuto)
        s.add_argument("--flusso", "-f", required=True, help="file TXT del flusso")
        return s

    s = con_flusso("elenca", "elenca le bollette contenute nel flusso")
    s.add_argument("--filtro", help='es. pagamento.tipo=bollettino')
    s = con_flusso("dati", "mostra i dati letti per una bolletta (JSON)")
    s.add_argument("--numero", "-n", required=True)
    s.add_argument("--campo")
    s = con_flusso("anteprima", "crea il PDF (o HTML) di una sola bolletta")
    s.add_argument("--numero", "-n", required=True)
    s.add_argument("--html", action="store_true", help="produce HTML invece del PDF")
    s = con_flusso("genera", "genera i PDF")
    s.add_argument("--modalita", "-m", choices=["unico", "singolo", "gruppi"])
    s.add_argument("--raggruppa-per")
    s.add_argument("--numeri", nargs="*", help="solo queste bollette")
    s.add_argument("--filtro", help='es. pagamento.tipo=bollettino')
    s.add_argument("--output", "-o", help="cartella di destinazione")
    s = con_flusso("verifica", "confronta i dati letti con un PDF di riferimento del sistema attuale")
    s.add_argument("--pdf", required=True)
    s = con_flusso("anonimizza", "crea un flusso di esempio con dati personali inventati")
    s.add_argument("--uscita", required=True)
    s.add_argument("--numeri", nargs="*")
    sub.add_parser("versioni", help="elenca le versioni salvate")
    s = sub.add_parser("salva-versione", help="salva una versione di template e configurazione")
    s.add_argument("descrizione")
    s = sub.add_parser("ripristina", help="ripristina una versione (rollback)")
    s.add_argument("id")
    sub.add_parser("strumenti", help="mostra gli strumenti disponibili per il chatbot (JSON)")
    sub.add_parser("documenta", help="rigenera docs/TRACCIATO.md dal tracciato YAML")

    a = ap.parse_args(argv)
    p = Progetto(a.cartella) if a.cartella else Progetto()
    filtro = None
    if getattr(a, "filtro", None):
        filtro = dict(x.split("=", 1) for x in a.filtro.split(","))

    if a.comando == "elenca":
        st = Strumenti(p, a.flusso)
        for r in st.elenca_bollette(filtro, limite=100000):
            print(f"{r['numero']}  {r['importo']:>10}  {r['pagamento']:<16} {r['rete']:<22} {r['intestatario']}")
    elif a.comando == "dati":
        _stampa(Strumenti(p, a.flusso).dati_bolletta(a.numero, a.campo))
    elif a.comando == "anteprima":
        print(p.anteprima(a.flusso, a.numero, "html" if a.html else "pdf"))
    elif a.comando == "genera":
        def avanz(i, n, num):
            print(f"\r  {i}/{n} bollette ({num})", end="", file=sys.stderr, flush=True)
        r = p.genera(a.flusso, modalita=a.modalita, raggruppa_per=a.raggruppa_per, numeri=a.numeri,
                     filtro=filtro, cartella_output=a.output, avanzamento=avanz)
        print(file=sys.stderr)
        _stampa(r)
    elif a.comando == "verifica":
        from .verifica import confronta
        _stampa(confronta(p.bollette(a.flusso), a.pdf))
    elif a.comando == "anonimizza":
        from .anonimizza import anonimizza
        n = anonimizza(p.tracciato, a.flusso, a.uscita, a.numeri)
        print(f"{n} bollette scritte in {a.uscita}. Controllare comunque il file prima di condividerlo.")
    elif a.comando == "versioni":
        _stampa(Strumenti(p, "").elenca_versioni())
    elif a.comando == "salva-versione":
        _stampa(Strumenti(p, "").salva_versione(a.descrizione))
    elif a.comando == "ripristina":
        _stampa(Strumenti(p, "").ripristina_versione(a.id))
    elif a.comando == "documenta":
        from .documenta import tracciato_markdown
        dest = p.radice / "docs" / "TRACCIATO.md"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(tracciato_markdown(p.tracciato), encoding="utf-8")
        print(dest)
    elif a.comando == "strumenti":
        _stampa(STRUMENTI_SCHEMA)


if __name__ == "__main__":
    main()
