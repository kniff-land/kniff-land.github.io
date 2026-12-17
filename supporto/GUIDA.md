# Pagina di supporto ANPR – messa in funzione

Tre pezzi:

- `support.html`: la pagina, pubblicata da GitHub Pages insieme al sito. Il link "Support" è nel menu della home.
- `supporto/worker.js`: il Cloudflare Worker `kniff-support`, che tiene la chiave API e parla con l'agente.
- `supporto/agente.md`: come creare l'agente sulla Claude Console (prompt e strumenti).

La pagina non contiene segreti: la chiave API sta solo nel Worker.

## 1. Creare l'agente sulla Console

1. Console → Managed Agents → crea un **ambiente** (environment) di tipo cloud, rete limitata, senza host aggiuntivi. Annota l'id (`env_…`).
2. Crea l'**agente** con i valori di `supporto/agente.md`. Annota l'id (`agent_…`).
3. Crea una **chiave API** dedicata (Settings → API keys), meglio in un workspace solo per il supporto, così le sessioni non si mescolano con altro lavoro.

## 2. Creare il Worker su Cloudflare

1. Cloudflare → Workers & Pages → Create → Worker, nome `kniff-support`.
2. Edit code: incolla tutto `supporto/worker.js` e fai Deploy.
3. Settings → Variables and Secrets:

| Nome | Tipo | Valore |
|---|---|---|
| `ANTHROPIC_API_KEY` | Secret | la chiave del punto 1.3 |
| `AGENT_ID` | Text | `agent_01N8T2RidrCH552GeaZbWbGy` (già creato il 16/12/2026) |
| `ENVIRONMENT_ID` | Text | `env_01KAnxm7frwZDNzXxih4CGki` (già creato il 16/12/2026) |
| `LICENZE` | Secret | numeri di licenza ammessi, separati da virgola |
| `FIRMA` | Secret | una stringa casuale di almeno 32 caratteri (il Worker non parte se è più corta) |
| `ORIGINE` | Text | `https://kniff-land.github.io` |
| `BUDGET_CENT` | Text | facoltativo, tetto per conversazione in centesimi di dollaro (predefinito 300) |

4. Settings → Bindings → Add → Rate limiting (consigliato, protegge da tentativi ripetuti e abusi):
   - `LIMITE`: 10 richieste ogni 60 secondi (avvio e risposte);
   - `LIMITE_STATO`: 60 richieste ogni 60 secondi (la pagina legge le risposte ogni 2-3 secondi).
5. Se l'indirizzo del Worker non è `https://kniff-support.kniff.workers.dev`, aggiornare `API_URL` in `support.html`.

Quando si rilascia una licenza nuova, aggiungerne il numero a `LICENZE`.

## Sicurezza (NIS2)

- Il Worker non parte se manca una variabile obbligatoria o se `FIRMA` è corta; accetta solo POST JSON dall'origine `ORIGINE`, fino a 300 KB.
- Il permesso di sessione dato alla pagina scade dopo 8 ore ed è firmato (HMAC-SHA256); massimo 30 messaggi per conversazione.
- Nei log del Worker finiscono solo codice di stato e messaggio tecnico, mai licenze, descrizioni o file.
- `support.html` ha una Content-Security-Policy con l'impronta (hash) dello script e dello stile: **se si modificano lo script o lo stile della pagina, bisogna ricalcolare gli hash**, altrimenti la pagina smette di funzionare.
- Chiave API: una sola, solo nel workspace "Supporto ANPR", solo come Secret del Worker; da ruotare se si sospetta una fuga.

## 3. Modulo per le schede

Oggi il pulsante "Apri una scheda" usa il modulo Google dei contatti del sito, con il riassunto nel primo campo. Meglio creare un modulo dedicato (campi: licenza, riassunto, contatto del tecnico) e mettere link e id del campo in `SCHEDA_URL` e `SCHEDA_CAMPO` in `support.html`.

## Privacy

- La pagina oscura i codici fiscali nel browser prima dell'invio, e il Worker li oscura di nuovo.
- Managed Agents non ha la conservazione zero dei dati: conversazioni e messaggi restano su Anthropic finché non si cancellano. Si vedono e si cancellano in Console → Sessions.
- Il file diagnostico dell'app ANPR deve già uscire senza dati di cittadini: l'oscuramento qui è solo una seconda difesa.
- L'agente non ha strumenti: non naviga in rete e non esegue comandi.

## Limiti noti

- I codici d'errore `ERR-…` citati nel prompt dell'agente saranno introdotti nell'app ANPR con il pacchetto diagnostico (piano help desk, fasi 2 e 3). Fino ad allora l'agente lavora sulla descrizione e sui log.
- La pagina accetta file di testo fino a 200 KB, non archivi zip.
- Managed Agents è in beta (`managed-agents-2026-04-01`).
