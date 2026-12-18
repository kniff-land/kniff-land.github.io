#!/usr/bin/env python3
"""Ricalcola le impronte (hash) di script e stile nella Content-Security-Policy
di support.html e officina.html. Da lanciare dopo ogni modifica a script o stile:
    python3 supporto/aggiorna-csp.py
"""
import base64, hashlib, pathlib, re

RADICE = pathlib.Path(__file__).resolve().parent.parent

def impronta(testo):
    return "'sha256-" + base64.b64encode(hashlib.sha256(testo.encode()).digest()).decode() + "'"

for nome in ("support.html", "officina.html"):
    p = RADICE / nome
    html = p.read_text(encoding="utf-8")
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    stile = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    if re.search(r'\sstyle="', html) or re.search(r"\son[a-z]+=", html):
        raise SystemExit(f"{nome}: attributi style= o on...= inline non sono ammessi dalla CSP")
    html = re.sub(r"script-src 'sha256-[^']+'", "script-src " + impronta(script), html)
    html = re.sub(r"style-src 'sha256-[^']+'", "style-src " + impronta(stile), html)
    p.write_text(html, encoding="utf-8")
    print(nome, "aggiornato")
