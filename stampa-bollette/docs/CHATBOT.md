# Il chatbot: come applicherà le modifiche sul PC

Nessuna AI è attiva oggi. Il motore è però già diviso in **strumenti** ben definiti
(`bollette/strumenti.py`), pronti per essere usati da un agente con l'API Claude (tool use).

## Come funzionerà

```
Utente ─► chat (finestra sul PC) ─► API Claude ─► "chiama lo strumento X con questi dati"
                                                        │
                       programma sul PC  ◄──────────────┘
                       Strumenti.esegui("X", {...})  → modifica file / genera anteprima
                                                        │
                       risultato (ok, errore, percorso del PDF) ──► di nuovo a Claude ─► risposta all'utente
```

1. Sul PC gira un piccolo programma di chat (prossima fase) che ha la chiave API.
2. Il programma passa all'API l'elenco `STRUMENTI_SCHEMA` (lo stesso JSON che stampa `stampa strumenti`).
3. Quando Claude decide di usare uno strumento, il programma esegue **in locale**
   `Strumenti(progetto, flusso).esegui(nome, argomenti)` e restituisce il risultato.
4. Il modello non scrive mai codice Python e non tocca il flusso originale: cambia **solo** i file
   del template (`templates/`), `config/stampa.yaml` e `config/correzioni.yaml`.

## Sicurezza delle modifiche

Ogni strumento che modifica qualcosa:
1. salva prima una **versione** (`.versioni/vNNNN`), quindi si può sempre tornare indietro;
2. **prova** subito il template generando l'HTML di una bolletta;
3. se la prova fallisce **annulla** la modifica e restituisce l'errore al chatbot;
4. accetta solo file nell'elenco consentito (niente `..`, niente codice).

## Strumenti disponibili

| Strumento | Cosa fa |
|---|---|
| `elenca_bollette` | elenco bollette del flusso (con filtro) |
| `dati_bolletta` | tutti i dati di una bolletta o di un campo |
| `leggi_file` | legge template/CSS/testi/impostazioni |
| `descrivi_tracciato` | descrive record e campi del flusso |
| `anteprima` | PDF o HTML di una bolletta |
| `genera` | produce i PDF (unico / singolo / gruppi, filtri) |
| `modifica_template` | sostituisce un pezzo di testo in un file del template |
| `imposta_testo` | cambia un testo fisso (`testi.yaml`) |
| `imposta_stampa` | cambia modalità, raggruppamento, ordinamento, filtri, nomi file |
| `correggi_dato` | corregge un dato stampato su una bolletta (o tutte) |
| `elenca_versioni` / `salva_versione` / `ripristina_versione` | storico e rollback |

## Esempi di richieste

* "Metti i bordi dei riquadri in verde" → `modifica_template(style.css, "--colore-principale: #3b3f99;", "--colore-principale: #1b7f3a;")` → `anteprima`.
* "Fammi un PDF separato per ogni rete" → `imposta_stampa("raggruppa_per", "fornitura.codice_rete")` + `genera(modalita="gruppi")`.
* "Per la bolletta 05058713 l'indirizzo di recapito è VIA NUOVA 1" → `correggi_dato("05058713", "recapito.indirizzo", "VIA NUOVA 1")`.
* "Torna com'era ieri" → `elenca_versioni` → `ripristina_versione("v0004")`.
