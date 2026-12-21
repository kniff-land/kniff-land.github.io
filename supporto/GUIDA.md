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

## 4. Officina (dalla scheda alla patch)

`officina.html` è una pagina riservata a Simone (non è collegata dal sito e non va indicizzata). Dopo una scheda la si apre, si incollano scheda e report anomalie e si preme **Avvia correzione**. Non parte mai da sola.

Tre agenti nell'area di lavoro "Supporto ANPR", configurazioni in `supporto/officina/`:

| Agente | Modello | Strumenti | Compito |
|---|---|---|---|
| Officina ANPR - Diagnosi | Sonnet 5.5 | read, glob, grep | unico agente che esplora il codice: trova la causa (file:riga), dice se è un guasto o configurazione |
| Officina ANPR - Revisore NIS2 | Sonnet 5.5 | read, glob, grep, bash | controlla la patch con la lista NIS2, verdetto APPROVATA / CON NOTE / DA RIFARE |
| Officina ANPR - Correttore | Opus 5.5 | bash, read, write, edit, glob, grep | capo: chiama gli altri due, scrive prima il test che fallisce, poi la correzione, esegue test, tsc ed eslint con `ANPR_MODE=mock` |

Il Correttore lavora verso l'obiettivo di `supporto/officina/obiettivo.md` (10 criteri, al massimo 3 giri di verifica). Alla fine lascia `patch.diff` e `rapporto.md`, che si scaricano dalla pagina.

Ambiente `officina-anpr`: cloud, rete limitata, **solo i gestori di pacchetti** (serve `npm ci`), nessun altro host, nessun MCP.

Creazione in Console: prima Diagnosi e Revisore, poi il Correttore. Il generatore della pagina "Crea" non accetta il campo `multiagent`: si crea il Correttore senza, poi nella sua pagina (Configurazione → Multiagente) si accende **Subagenti**, si toglie "Può definire agenti propri" e si aggiungono Diagnosi e Revisore come agenti salvati. Nel JSON in `supporto/officina/correttore.json` gli id sono segnaposto (`ID_DIAGNOSI`, `ID_REVISORE`).

Creati il 18/12/2026 nell'area di lavoro "Supporto ANPR":

| Cosa | Id |
|---|---|
| Ambiente `officina-anpr` | `env_01W5y8bLV1K6YucwBR4FFKuP` |
| Officina ANPR - Diagnosi | `agent_017vouafPRzjjseUxngi4G4C` |
| Officina ANPR - Revisore NIS2 | `agent_017vouaffNSy5CyohwhEcDob` |
| Officina ANPR - Correttore | `agent_01SwmfrzooMrn5TSq7VZqKy8` |

Da aggiungere al Worker:

| Nome | Tipo | Valore |
|---|---|---|
| `CORRETTORE_ID` | variabile | id dell'agente Correttore |
| `OFFICINA_ENV_ID` | variabile | id dell'ambiente `officina-anpr` |
| `OFFICINA_BUDGET_CENT` | variabile | tetto di spesa per avvio in centesimi (predefinito 1500) |
| `REPO_URL` | variabile | facoltativa, predefinito `https://github.com/terrasmn-ai/anpr-webapp` |
| `OFFICINA_CHIAVE` | **secret** | almeno 32 caratteri casuali; è la "chiave dell'officina" che si scrive nella pagina |
| `GITHUB_TOKEN` | **secret** | token GitHub *fine-grained*, solo repository `anpr-webapp`, permesso **Contents: Read-only**, scadenza 90 giorni |

Senza queste voci il Worker risponde "Officina non configurata" e il supporto normale continua a funzionare.

Sicurezza:
- Il token GitHub non entra mai nel contenitore degli agenti: Anthropic lo usa solo per clonare. È in sola lettura, quindi gli agenti non possono fare push né aprire PR.
- Le prove girano nel cloud con il simulatore ANPR e un database vuoto: niente chiavi PDND, niente dati di cittadini, nessun contatto con il computer di Simone o con i server degli enti.
- La patch arriva come file: Simone la mette su un ramo `patch/…`, apre la PR, la prova con `prova-ramo.bat` e solo dopo la unisce e la pubblica.
- Pagina e Worker oscurano i codici fiscali. La chiave dell'officina resta solo in memoria nella pagina.
- Per `officina.html` vale la stessa regola degli hash CSP: dopo ogni modifica eseguire `python3 supporto/aggiorna-csp.py`.

## Privacy

- La pagina oscura i codici fiscali nel browser prima dell'invio, e il Worker li oscura di nuovo.
- Managed Agents non ha la conservazione zero dei dati: conversazioni e messaggi restano su Anthropic finché non si cancellano. Si vedono e si cancellano in Console → Sessions.
- Il file diagnostico dell'app ANPR deve già uscire senza dati di cittadini: l'oscuramento qui è solo una seconda difesa.
- L'agente non ha strumenti: non naviga in rete e non esegue comandi.

## Limiti noti

- I codici d'errore `ERR-…` citati nel prompt dell'agente saranno introdotti nell'app ANPR con il pacchetto diagnostico (piano help desk, fasi 2 e 3). Fino ad allora l'agente lavora sulla descrizione e sui log.
- La pagina accetta file di testo fino a 200 KB, non archivi zip.
- Managed Agents è in beta (`managed-agents-2026-04-01`).
