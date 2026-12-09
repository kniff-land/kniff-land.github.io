"""Test sul flusso di esempio anonimizzato.  Avvio:  python -m pytest -q"""
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from bollette.motore import Progetto
from bollette.strumenti import ErroreStrumento, Strumenti, STRUMENTI_SCHEMA

RADICE = Path(__file__).resolve().parent.parent
ESEMPIO = RADICE / "esempi" / "FAT_GPL_ESEMPIO"


@pytest.fixture()
def progetto(tmp_path):
    """Copia di lavoro del progetto, cosi' i test non toccano i file veri."""
    for c in ("config", "templates", "esempi"):
        shutil.copytree(RADICE / c, tmp_path / c)
    return Progetto(tmp_path)


def test_lettura_flusso(progetto):
    b = progetto.bollette(progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")
    assert len(b) == 8
    tipi = {x["pagamento"]["tipo"] for x in b}
    assert {"addebito", "bollettino", "nulla_da_pagare"} <= tipi


def test_modello_bolletta(progetto):
    b = {x["numero"]: x for x in progetto.bollette(progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")}
    x = b["05058713"]
    assert x["pagamento"]["importo"] == Decimal("73.20")
    assert x["pagamento"]["scadenza"] == "19/10/2026"
    assert x["consumi"]["fatturati"] == Decimal("13")
    assert x["fornitura"]["consumo_annuo"] == Decimal("100.00")
    assert [l["etichetta"] for l in x["letture"]] == ["Lettura Precedente", "Lettura Precedente", "Ultima Lettura"]
    aree = [a["titolo"] for a in x["dettaglio"]]
    assert aree == ["Spesa per la materia Gas GPL", "Spesa per il trasporto e la gestione del contatore",
                    "Imposte", "Altre Partite"]
    # la somma delle aree corrisponde al totale imponibile + IVA
    somma = sum(i["importo"] for a in x["dettaglio"] for i in a["importi"])
    iva = sum(i["importo"] for i in x["iva"])
    assert somma + iva == x["totale_bolletta"]


def test_insoluti(progetto):
    b = {x["numero"]: x for x in progetto.bollette(progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")}
    p = b["04098566"]["precedenti"]
    assert p["esito"] == "DI" and len(p["insoluti"]) == 2 and p["totale_insoluti"] == Decimal("890.90")


def test_html(progetto):
    for b in progetto.bollette(progetto.radice / "esempi" / "FAT_GPL_ESEMPIO"):
        html = progetto.renderer.html(b)
        assert b["numero"] in html and "DETTAGLIO BOLLETTA" in html
        assert ("Ricevuta di Accredito" in html) == b["pagamento"]["bollettino"]["presente"]


def test_correzione_dati(progetto):
    st = Strumenti(progetto, progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")
    st.correggi_dato("05058713", "recapito.indirizzo", "VIA NUOVA 99", "test")
    assert st.dati_bolletta("05058713", "recapito.indirizzo") == "VIA NUOVA 99"


def test_modifica_e_rollback(progetto):
    st = Strumenti(progetto, progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")
    css = "templates/bolletta_gpl/style.css"
    r = st.modifica_template(css, "--colore-principale: #3b3f99;", "--colore-principale: #c00000;")
    assert "#c00000" in st.leggi_file(css)
    st.ripristina_versione(r["versione_precedente"])
    assert "#3b3f99" in st.leggi_file(css)


def test_modifica_rotta_viene_annullata(progetto):
    st = Strumenti(progetto, progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")
    tpl = "templates/bolletta_gpl/bolletta.html.j2"
    prima = st.leggi_file(tpl)
    with pytest.raises(ErroreStrumento):
        st.modifica_template(tpl, "{{ b.numero }}</b> del", "{{ b.numero </b> del")
    assert st.leggi_file(tpl) == prima


def test_file_non_modificabili(progetto):
    st = Strumenti(progetto, progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")
    with pytest.raises(ErroreStrumento):
        st.leggi_file("bollette/motore.py")
    with pytest.raises(ErroreStrumento):
        st.leggi_file("../segreti.txt")


def test_impostazioni_stampa(progetto):
    st = Strumenti(progetto, progetto.radice / "esempi" / "FAT_GPL_ESEMPIO")
    st.imposta_stampa("modalita", "gruppi")
    assert progetto.impostazioni["modalita"] == "gruppi"
    with pytest.raises(ErroreStrumento):
        st.imposta_stampa("modalita", "boh")


def test_schema_strumenti():
    nomi = {s["name"] for s in STRUMENTI_SCHEMA}
    assert {"anteprima", "genera", "modifica_template", "ripristina_versione"} <= nomi
    for s in STRUMENTI_SCHEMA:
        assert hasattr(Strumenti, s["name"])


def test_anonimizzazione_mantiene_colonne(progetto, tmp_path):
    from bollette.anonimizza import anonimizza
    dest = tmp_path / "anon.txt"
    n = anonimizza(progetto.tracciato, ESEMPIO, dest)
    assert n == 8
    a = ESEMPIO.read_text(encoding="cp1252").splitlines()
    b = dest.read_text(encoding="cp1252").splitlines()
    assert len(a) == len(b) and all(len(x) == len(y) for x, y in zip(a, b))


def test_pdf(progetto):
    pytest.importorskip("playwright")
    try:
        r = progetto.genera(progetto.radice / "esempi" / "FAT_GPL_ESEMPIO", modalita="gruppi",
                            raggruppa_per="pagamento.tipo")
    except RuntimeError as e:
        pytest.skip(str(e))
    assert len(r["file"]) == 3 and r["bollette"] == 8
