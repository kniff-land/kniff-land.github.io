"""Da modello dati a HTML (Jinja2) e da HTML a PDF.

Tre motori PDF intercambiabili (impostazione `motore_pdf` in stampa.yaml):
  - browser    : usa Microsoft Edge o Google Chrome gia' installati (predefinito, nessuna installazione).
  - chromium   : usa Playwright + Chromium scaricato a parte.
  - weasyprint : alternativa Python (su Windows richiede GTK/Pango).
"""
from __future__ import annotations

import base64
import os
import io
import mimetypes
from decimal import Decimal
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup


# ----------------------------------------------------------------- filtri Jinja
def _dec(v):
    if v in (None, ""):
        return None
    if isinstance(v, Decimal):
        return v
    try:
        return Decimal(str(v).replace(".", "").replace(",", ".")) if isinstance(v, str) else Decimal(str(v))
    except Exception:
        return None


def euro(v, decimali: int = 2) -> str:
    """1032.6 -> '1.032,60'"""
    d = _dec(v)
    if d is None:
        return ""
    s = f"{d:,.{decimali}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def decimali(v, n: int = 6) -> str:
    d = _dec(v)
    if d is None:
        return ""
    return f"{d:.{n}f}".replace(".", ",")


def migliaia(v) -> str:
    """1045 -> '1.045' (intero con separatore delle migliaia)"""
    d = _dec(v)
    if d is None:
        return "0"
    return f"{int(d.to_integral_value()):,d}".replace(",", ".")


def intero(v) -> str:
    d = _dec(v)
    if d is None:
        return "0"
    return f"{int(d.to_integral_value()):d}"


class Renderer:
    def __init__(self, cartella_template: str | Path, impostazioni: dict | None = None):
        self.cartella = Path(cartella_template)
        self.impostazioni = impostazioni or {}
        self.env = Environment(
            loader=FileSystemLoader(str(self.cartella)),
            autoescape=select_autoescape(["html", "j2"]),
            trim_blocks=False,
        )
        self.env.filters.update(euro=euro, decimali=decimali, intero=intero, migliaia=migliaia)
        self.ricarica()

    def ricarica(self):
        self.testi = self._marca_html(yaml.safe_load((self.cartella / "testi.yaml").read_text(encoding="utf-8")))
        self.css = (self.cartella / "style.css").read_text(encoding="utf-8")
        logo = self.testi.get("azienda", {}).get("logo")
        self.logo_uri = ""
        if logo:
            p = (self.cartella / str(logo)).resolve()
            if p.exists():
                mime = mimetypes.guess_type(p.name)[0] or "image/png"
                self.logo_uri = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

    def _marca_html(self, x):
        """I testi del file testi.yaml possono contenere HTML semplice."""
        if isinstance(x, dict):
            return {k: self._marca_html(v) for k, v in x.items()}
        if isinstance(x, list):
            return [self._marca_html(v) for v in x]
        if isinstance(x, str):
            return Markup(x)
        return x

    def html(self, bolletta: dict, **extra) -> str:
        tpl = self.env.get_template(self.impostazioni.get("file_template", "bolletta.html.j2"))
        return tpl.render(
            b=bolletta,
            testi=self.testi,
            css=Markup(self.css),
            logo_uri=self.logo_uri,
            impostazioni=self.impostazioni,
            sequenza=extra.get("sequenza", ""),
            lavorazione=self.impostazioni.get("lavorazione", ""),
            nome_flusso=extra.get("nome_flusso", ""),
        )


# ----------------------------------------------------------------- motori PDF
class MotoreChromium:
    def __init__(self, eseguibile: str | None = None):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        try:
            eseguibile = eseguibile or os.environ.get("BOLLETTE_CHROMIUM") or None
            self._browser = self._pw.chromium.launch(executable_path=eseguibile)
        except Exception as e:  # browser non installato
            self._pw.stop()
            raise RuntimeError(
                "Chromium non trovato. Esegui una volta:  python -m playwright install chromium"
            ) from e
        self._page = self._browser.new_page()

    def pdf(self, html: str) -> bytes:
        self._page.set_content(html, wait_until="load")
        return self._page.pdf(prefer_css_page_size=True, print_background=True)

    def chiudi(self):
        self._browser.close()
        self._pw.stop()


class MotoreWeasyPrint:
    def __init__(self):
        import weasyprint  # noqa: F401
        self._w = weasyprint

    def pdf(self, html: str) -> bytes:
        return self._w.HTML(string=html).write_pdf()

    def chiudi(self):
        pass


class MotoreBrowser:
    """Usa il browser gia' installato sul PC (Microsoft Edge o Google Chrome) da riga
    di comando, in modalita' invisibile. Non installa nessun programma aggiuntivo:
    e' il motore consigliato su Windows 11 con "Controllo intelligente delle app"."""

    PERCORSI = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]

    def __init__(self, eseguibile: str | None = None):
        import shutil
        import tempfile
        candidati = [eseguibile, os.environ.get("BOLLETTE_BROWSER"), os.environ.get("BOLLETTE_CHROMIUM")]
        candidati += self.PERCORSI
        candidati += [shutil.which(n) for n in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chrome")]
        self.exe = next((c for c in candidati if c and Path(c).exists()), None)
        if not self.exe:
            raise RuntimeError("Non trovo Microsoft Edge ne' Google Chrome. Indica il percorso in "
                               "config/stampa.yaml alla voce 'browser'.")
        import threading
        self._tmp = Path(tempfile.mkdtemp(prefix="bollette_"))
        self._n = 0
        self._lock = threading.Lock()

    def pdf(self, html: str, profilo: str = "profilo") -> bytes:
        import subprocess
        with self._lock:
            self._n += 1
            n = self._n
        src = self._tmp / f"b{n}.html"
        out = self._tmp / f"b{n}.pdf"
        src.write_text(html, encoding="utf-8")
        cmd = [self.exe, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
               "--disable-extensions", f"--user-data-dir={self._tmp / profilo}",
               f"--print-to-pdf={out}", src.resolve().as_uri()]
        if os.name != "nt":
            cmd.insert(1, "--no-sandbox")
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        if not out.exists():
            raise RuntimeError(f"il browser non ha prodotto il PDF ({self.exe})")
        dati = out.read_bytes()
        src.unlink(missing_ok=True)
        out.unlink(missing_ok=True)
        return dati

    def pdf_molti(self, htmls: list[str], lavoratori: int = 4, avanzamento=None) -> list[bytes]:
        """Stampa piu' bollette in parallelo (un processo del browser per lavoratore)."""
        import threading
        from concurrent.futures import ThreadPoolExecutor
        risultati: list[bytes | None] = [None] * len(htmls)
        fatti = [0]

        def lavora(i):
            risultati[i] = self.pdf(htmls[i], profilo=f"profilo{threading.get_ident()}")
            fatti[0] += 1
            if avanzamento:
                avanzamento(fatti[0])

        with ThreadPoolExecutor(max_workers=lavoratori) as ex:
            list(ex.map(lavora, range(len(htmls))))
        return risultati  # type: ignore[return-value]

    def chiudi(self):
        import shutil
        shutil.rmtree(self._tmp, ignore_errors=True)


def crea_motore(nome: str, chromium: str | None = None, browser: str | None = None):
    """nome: browser (Edge/Chrome gia' installato) | chromium (Playwright) | weasyprint"""
    nome = (nome or "browser").lower()
    if nome == "weasyprint":
        return MotoreWeasyPrint()
    if nome == "chromium":
        return MotoreChromium(chromium)
    return MotoreBrowser(browser)


def unisci_pdf(parti: list[bytes], fronte_retro: bool = False) -> bytes:
    """Unisce piu' PDF; con fronte_retro ogni bolletta occupa un numero pari di pagine."""
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter()
    for p in parti:
        r = PdfReader(io.BytesIO(p))
        for pg in r.pages:
            w.add_page(pg)
        if fronte_retro and len(r.pages) % 2 == 1:
            box = r.pages[0].mediabox
            w.add_blank_page(width=box.width, height=box.height)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def conta_pagine(pdf: bytes) -> int:
    from pypdf import PdfReader
    return len(PdfReader(io.BytesIO(pdf)).pages)
