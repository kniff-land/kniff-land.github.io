# Stampa bollette da flusso — kniff.ai

Programma che legge un **flusso TXT a tracciato fisso** (oggi: bollette Gas GPL, file `FAT_GPL_...`)
e produce i **PDF delle bollette** su un modello grafico predefinito.
In futuro un **chatbot** (API Claude) lo governerà: modificherà il modello, i testi, le regole di
stampa e i dati stampati, usando gli strumenti già pronti in `bollette/strumenti.py`.

Gira su **un solo PC Windows**, senza server e senza cloud.

---

## 1. Installazione (una volta sola)

Non servono file .bat né programmi da scaricare oltre a Python: i PDF vengono creati con
**Microsoft Edge**, che è già presente su Windows. Così il "Controllo intelligente delle app"
di Windows 11 non blocca nulla e **non va disattivato**.

1. Installa **Python 3.12** da <https://www.python.org/downloads/>
   (oppure dal Microsoft Store cercando "Python 3.12").
2. Scarica questa cartella `stampa-bollette` sul PC, ad esempio in `C:\kniff\stampa-bollette`.
3. Apri il **Prompt dei comandi**: tasto Windows, scrivi `cmd`, Invio. Poi digita una riga alla volta:

```bat
cd C:\kniff\stampa-bollette
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

La prima riga entra nella cartella, la seconda crea un ambiente Python separato (cartella `.venv`),
la terza installa tre librerie (Jinja2, PyYAML, pypdf).

> Se `py` non viene riconosciuto, usa `python` al suo posto.
> Se Windows bloccasse la cartella `.venv`, puoi farne a meno: `py -m pip install --user -r requirements.txt`
> e poi in tutti i comandi qui sotto scrivi `py -m bollette` invece di `.venv\Scripts\python -m bollette`.

## 2. Uso dalla riga di comando

Ogni volta: apri il Prompt dei comandi ed entra nella cartella (`cd C:\kniff\stampa-bollette`).
Il programma si lancia sempre così: **`.venv\Scripts\python -m bollette <comando>`**.

| Cosa vuoi fare | Comando |
|---|---|
| Vedere le bollette contenute nel flusso | `.venv\Scripts\python -m bollette elenca --flusso esempi\FAT_GPL_ESEMPIO` |
| Anteprima di **una** bolletta (PDF) | `.venv\Scripts\python -m bollette anteprima --flusso esempi\FAT_GPL_ESEMPIO --numero 05058713` |
| Aprire l'anteprima | `start output\anteprime\anteprima_05058713.pdf` |
| Generare **tutte** le bollette | `.venv\Scripts\python -m bollette genera --flusso C:\flussi\FAT_GPL_20260916_01_0I` |
| Un PDF per bolletta | `... genera --flusso ... --modalita singolo` |
| Un PDF per gruppo (es. per tipo di pagamento) | `... genera --flusso ... --modalita gruppi --raggruppa-per pagamento.tipo` |
| Solo alcune bollette | `... genera --flusso ... --numeri 05058713 04098566` |
| Solo un tipo | `... genera --flusso ... --filtro pagamento.tipo=bollettino` |
| Vedere tutti i dati letti da una bolletta | `... dati --flusso ... --numero 05058713` |
| Confrontare con il PDF del sistema attuale | `... verifica --flusso ... --pdf C:\...\_TOT.pdf` |
| Salvare / elencare / ripristinare versioni | `... salva-versione "prima delle modifiche"` · `... versioni` · `... ripristina v0003` |

(`...` = `.venv\Scripts\python -m bollette`. Se Windows lo consente, `stampa.bat` è una scorciatoia
per la stessa cosa: `stampa elenca --flusso ...`.)

Se Edge non venisse trovato, scrivi il percorso di `msedge.exe` (o di `chrome.exe`) in
`config\stampa.yaml` alla voce `browser`.

I PDF finiscono nella cartella **`output\`** (le anteprime in `output\anteprime\`), insieme a un
`..._REPORT.json` con il riepilogo (numero bollette, tipi di pagamento, pagine, buste per numero di fogli).

Il file `esempi\FAT_GPL_ESEMPIO` contiene 8 bollette **anonimizzate** (nomi, indirizzi, codici
inventati) per provare il programma. **I flussi reali non vanno mai messi in questo repository**:
tienili in una cartella del PC (ad esempio `C:\flussi\`).

## 3. Cosa si può cambiare senza toccare il codice

| File | Cosa contiene |
|---|---|
| `config\stampa.yaml` | modalità (unico / singolo / gruppi), raggruppamento, ordinamento, filtro, nomi dei file, fronte-retro, bollettino |
| `templates\bolletta_gpl\bolletta.html.j2` | la struttura della bolletta (HTML) |
| `templates\bolletta_gpl\style.css` | colori, caratteri, misure (i colori principali sono in cima) |
| `templates\bolletta_gpl\testi.yaml` | tutti i testi fissi: messaggi, sportelli, pagine informative, logo |
| `config\correzioni.yaml` | correzioni ai dati stampati di una o tutte le bollette (il flusso non viene toccato) |
| `config\tracciato_gpl.yaml` | la mappatura del flusso: posizione di ogni campo (vedi `docs\TRACCIATO.md`) |

Prima di modifiche importanti: `stampa salva-versione "descrizione"`. Se qualcosa va storto:
`stampa versioni` e poi `stampa ripristina <id>`.

**Logo**: copia il file del logo (png o svg) in `templates\bolletta_gpl\` e scrivi il nome del file
in `testi.yaml` alla voce `azienda.logo`.

## 4. Come funziona (in breve)

```
flusso TXT ──► tracciato.py ──► modello.py ──► template HTML/CSS ──► Edge ──► PDF
              (legge i campi    (bolletta come   (Jinja2)                         (unico / singolo /
               dal YAML)         dati ordinati)                                    gruppi)
```

* `bollette/tracciato.py` – parser generico: tutte le posizioni stanno in `config/tracciato_gpl.yaml`.
* `bollette/modello.py` – costruisce la "bolletta" (intestatario, fornitura, letture, sintesi, dettaglio...).
* `bollette/render.py` – HTML con Jinja2, PDF con Edge/Chrome già installati (in alternativa Playwright o WeasyPrint).
* `bollette/motore.py` – correzioni, filtri, ordinamento, raggruppamento, report.
* `bollette/strumenti.py` – le azioni per il chatbot (vedi `docs/CHATBOT.md`).
* `bollette/versioni.py` – storico versioni e rollback (cartella `.versioni\`).
* `bollette/verifica.py` – confronto automatico con il PDF del sistema attuale.
* `bollette/anonimizza.py` – crea flussi di esempio senza dati personali.

## 5. Stato attuale

* Mappatura del tracciato: vedi `docs/TRACCIATO.md`, con l'elenco dei campi ancora incerti.
* Verifica sul flusso reale di settembre 2026 (316 bollette): **17.029 valori controllati, 17.027 uguali**
  al PDF prodotto dal sistema attuale. Unica differenza: in 1 bolletta "nulla da pagare" il sistema
  attuale non stampa il costo medio (regola da chiarire).
* Conteggi per tipo di pagamento identici al report attuale (231 addebito, 82 bollettino, 2 nulla da pagare, 1 altro).
* 316 bollette generate in circa 1 minuto e mezzo (4 in parallelo, impostazione `lavoratori`).

Limiti noti (prossimi passi):
* il **bollettino postale** è un facsimile: mancano il datamatrix e il layout certificato Poste;
* manca il **datamatrix / codice a barre postale** sulla prima pagina e l'ordinamento per scaglioni postali (AM/CP/EU);
* il logo va aggiunto (vedi sopra); il carattere è simile ma non identico a quello attuale.

## 6. Test

```bat
.venv\Scripts\python -m pip install -r requirements-extra.txt
.venv\Scripts\python -m pytest -q
```
