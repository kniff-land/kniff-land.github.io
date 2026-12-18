// Worker "kniff-support": collega la pagina support.html all'agente di
// assistenza costruito sulla Claude Console (Managed Agents).
//
// La chiave API resta qui, mai nella pagina. Il Worker:
//   1. controlla il numero di licenza dell'ente (variabile LICENZE);
//   2. oscura di nuovo i codici fiscali nel file del problema;
//   3. apre una sessione con l'agente e gli passa file e descrizione;
//   4. restituisce alla pagina le risposte dell'agente.
//
// Variabili da impostare su Cloudflare (Settings -> Variables and Secrets):
//   ANTHROPIC_API_KEY  (secret)  chiave API della Console
//   AGENT_ID           id dell'agente, es. agent_01...
//   ENVIRONMENT_ID     id dell'ambiente, es. env_01...
//   LICENZE            (secret)  numeri di licenza ammessi, separati da virgola
//   FIRMA              (secret)  una stringa casuale lunga, per firmare le sessioni
//   ORIGINE            indirizzo del sito, es. https://kniff-land.github.io
//   BUDGET_CENT        facoltativo: tetto di spesa per sessione in centesimi di dollaro (predefinito 300 = 3 $)
//   LIMITE             consigliato: binding "Rate limiting" di Cloudflare per avvio e
//                      risposte (10 richieste ogni 60 secondi per indirizzo IP)
//   LIMITE_STATO       consigliato: binding "Rate limiting" per la lettura delle risposte,
//                      che la pagina chiede ogni 2-3 secondi (60 ogni 60 secondi)
//
// Officina (facoltativa: senza queste variabili le azioni "officina_*" sono spente):
//   OFFICINA_CHIAVE     (secret)  chiave che solo Simone conosce, almeno 32 caratteri
//   CORRETTORE_ID       id dell'agente "Officina ANPR - Correttore"
//   OFFICINA_ENV_ID     id dell'ambiente dell'officina (con npm)
//   GITHUB_TOKEN        (secret)  token GitHub in SOLA LETTURA sul repository dell'app
//   REPO_URL            facoltativo, predefinito https://github.com/terrasmn-ai/anpr-webapp
//   OFFICINA_BUDGET_CENT facoltativo, tetto per correzione in centesimi (predefinito 1500 = 15 $)
// Vedi supporto/GUIDA.md e supporto/officina/.
//
// Sicurezza (NIS2): il Worker rifiuta di partire se ORIGINE, FIRMA, chiave o id
// mancano; le sessioni scadono dopo DURATA_ORE; i tentativi di licenza sbagliati
// e le richieste troppo grandi sono respinti; nei log non finiscono licenze,
// descrizioni o file, solo codici di stato.

const API = "https://api.anthropic.com/v1";
const MAX_FILE = 200_000; // caratteri del file del problema
const MAX_TESTO = 4_000; // caratteri di un messaggio
const MAX_CORPO = 300_000; // byte di una richiesta
const DURATA_ORE = 8; // validità del permesso di sessione dato alla pagina
const MAX_MESSAGGI = 30; // messaggi del tecnico per sessione
const MAX_FILE_OFFICINA = 1_000_000; // byte di un file scaricato dall'officina

// Rubrica del valutatore: è il "goal" che il Correttore deve raggiungere (copia di supporto/officina/obiettivo.md).
const OBIETTIVO = `Il lavoro è finito quando TUTTI i criteri sono veri. Ogni criterio si verifica da solo.
1. Esiste /mnt/session/outputs/rapporto.md con: sintomo, causa con almeno un riferimento file:riga, decisione (patch oppure "non è un guasto del programma").
2. Se la decisione è "non è un guasto del programma": il rapporto spiega perché e dà all'ente passi concreti; non esiste patch.diff. In questo caso i criteri da 3 a 10 non si applicano e il repository resta senza modifiche.
3. Esiste /mnt/session/outputs/patch.diff, non vuoto, prodotto da git diff main nel repository.
4. La patch aggiunge o modifica almeno un test che riproduce il guasto; il rapporto dice che quel test falliva prima della correzione e passa dopo.
5. npm test passa senza test saltati, disattivati o rimossi; il rapporto riporta il numero di test passati.
6. npx tsc --noEmit termina senza errori ed npx eslint sui file cambiati non segnala errori.
7. La patch non aggiunge chiamate di rete verso servizi diversi da PDND e ANPR, né nuove dipendenze non motivate.
8. La patch e il rapporto non contengono codici fiscali, nomi o altri dati personali, né chiavi o segreti.
9. Il verdetto del Revisore NIS2 è APPROVATA o APPROVATA CON NOTE, ed è riportato nel rapporto.
10. Solo se c'è una patch: CHANGELOG.md ha una voce per la correzione sotto "Non ancora rilasciato".`;

// Codice fiscale, anche con omocodia (cifre sostituite da lettere).
const CF = /\b[A-Z]{6}[0-9LMNPQRSTUV]{2}[ABCDEHLMPRST][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]\b/gi;

export function oscura(testo) {
  return String(testo ?? "").replace(CF, "[CF OSCURATO]");
}

function headersApi(env) {
  return {
    "content-type": "application/json",
    "x-api-key": env.ANTHROPIC_API_KEY,
    "anthropic-version": "2026-10-21",
    "anthropic-beta": "managed-agents-2026-04-01",
  };
}

async function api(env, metodo, percorso, corpo, { testo: comeTesto = false } = {}) {
  const r = await fetch(API + percorso, {
    method: metodo,
    headers: headersApi(env),
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  const testo = await r.text();
  if (!r.ok) throw new Errore(502, `API ${r.status}: ${testo.slice(0, 300)}`);
  if (comeTesto) return testo;
  return testo ? JSON.parse(testo) : {};
}

class Errore extends Error {
  constructor(stato, messaggio) {
    super(messaggio);
    this.stato = stato;
  }
}

// --- firma della sessione: chi non ha aperto la sessione non può leggerla ---

function controllaConfigurazione(env) {
  const manca = ["ANTHROPIC_API_KEY", "AGENT_ID", "ENVIRONMENT_ID", "LICENZE", "FIRMA", "ORIGINE"].filter((k) => !env[k]);
  if (manca.length) throw new Errore(500, `configurazione incompleta: ${manca.join(", ")}`);
  if (String(env.FIRMA).length < 32) throw new Errore(500, "FIRMA troppo corta (servono almeno 32 caratteri)");
}

function uguali(a, b) {
  a = String(a);
  b = String(b);
  let diff = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) diff |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return diff === 0;
}

async function chiave(env) {
  return crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(env.FIRMA),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
}

async function firma(env, sessione) {
  const sig = await crypto.subtle.sign("HMAC", await chiave(env), new TextEncoder().encode(sessione));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Il permesso dato alla pagina è "scadenza.firma": la firma copre id e scadenza.
async function permesso(env, sessione) {
  const scadenza = Date.now() + DURATA_ORE * 3600_000;
  return `${scadenza}.${await firma(env, `${sessione}|${scadenza}`)}`;
}

async function controllaFirma(env, sessione, token) {
  if (typeof sessione !== "string" || !/^[\w-]{4,100}$/.test(sessione)) throw new Errore(400, "Sessione non valida");
  const [scadenza, sig] = String(token || "").split(".");
  if (!/^\d{13}$/.test(scadenza || "") || !sig) throw new Errore(403, "Sessione non riconosciuta");
  if (!uguali(sig, await firma(env, `${sessione}|${scadenza}`))) throw new Errore(403, "Sessione non riconosciuta");
  if (Number(scadenza) < Date.now()) throw new Errore(403, "Sessione scaduta: ricarica la pagina e riparti");
}

function controllaLicenza(env, licenza) {
  const ammesse = String(env.LICENZE || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const data = String(licenza || "").trim();
  if (!data || !ammesse.some((l) => uguali(l, data))) {
    throw new Errore(403, "Numero di licenza non riconosciuto");
  }
}

// --- azioni ---

async function avvia(env, dati) {
  controllaLicenza(env, dati.licenza);
  const descrizione = oscura(String(dati.descrizione || "").slice(0, MAX_TESTO)).trim();
  const file = oscura(String(dati.file || "").slice(0, MAX_FILE));
  if (!descrizione && !file) throw new Errore(400, "Descrivi il problema o carica il file");

  const budget = String(parseInt(env.BUDGET_CENT || "300", 10) || 300);
  const sessione = await api(env, "POST", "/sessions", {
    agent: env.AGENT_ID,
    environment_id: env.ENVIRONMENT_ID,
    title: `Supporto ANPR - licenza ${String(dati.licenza).trim()}`,
    budget: { type: "limit", max_list_cost: { amount: budget, currency: "USD" } },
  });

  const parti = [`Licenza: ${String(dati.licenza).trim()}`];
  if (descrizione) parti.push(`Descrizione del tecnico:\n${descrizione}`);
  if (file) parti.push(`File del problema (${oscura(String(dati.nomeFile || "senza nome")).slice(0, 120)}):\n<file>\n${file}\n</file>`);
  await invia(env, sessione.id, parti.join("\n\n"));

  return { sessione: sessione.id, token: await permesso(env, sessione.id) };
}

async function invia(env, sessione, testo) {
  await api(env, "POST", `/sessions/${sessione}/events`, {
    events: [{ type: "user.message", content: [{ type: "text", text: testo }] }],
  });
}

async function rispondi(env, dati) {
  await controllaFirma(env, dati.sessione, dati.token);
  const testo = oscura(String(dati.testo || "").slice(0, MAX_TESTO)).trim();
  if (!testo) throw new Errore(400, "Messaggio vuoto");
  const { utente } = await stato(env, dati, { soloConteggio: true });
  if (utente >= MAX_MESSAGGI) throw new Errore(400, "Questa conversazione è troppo lunga: apri una scheda");
  await invia(env, dati.sessione, testo);
  return { ok: true };
}

// Legge tutti gli eventi della sessione e restituisce i messaggi dell'agente
// e se il suo turno è finito.
async function stato(env, dati, { soloConteggio = false } = {}) {
  await controllaFirma(env, dati.sessione, dati.token);
  const eventi = [];
  let pagina = null;
  for (let i = 0; i < 20; i++) {
    const q = pagina ? `?page=${encodeURIComponent(pagina)}` : "";
    const r = await api(env, "GET", `/sessions/${dati.sessione}/events${q}`);
    eventi.push(...(r.data || []));
    pagina = r.next_page;
    if (!pagina) break;
  }

  const messaggi = [];
  const valutazioni = [];
  let finito = false;
  let fine = null;
  const utenti = new Set();
  const daNegare = [];
  for (const e of eventi) {
    if (e.type === "agent.message") {
      const t = (e.content || []).filter((b) => b.type === "text").map((b) => b.text).join("\n");
      if (t) {
        messaggi.push(t);
        finito = false;
      }
    } else if (e.type === "user.message") {
      utenti.add(e.id);
      finito = false;
    } else if (e.type === "span.outcome_evaluation_end") {
      valutazioni.push({ giro: e.iteration, esito: e.result, spiegazione: String(e.explanation || "").slice(0, 2000) });
    } else if (e.type === "session.status_running") {
      finito = false;
    } else if (e.type === "session.status_terminated") {
      finito = true;
      fine = "terminated";
    } else if (e.type === "session.status_idle") {
      const motivo = e.stop_reason?.type;
      if (motivo === "requires_action") {
        // Nessuno sorveglia gli strumenti dell'agente: ogni richiesta in sospeso viene negata.
        for (const id of e.stop_reason?.event_ids || []) daNegare.push(id);
        finito = false;
      } else {
        finito = true;
        fine = motivo || "end_turn";
      }
    }
  }
  if (soloConteggio) return { utente: utenti.size };
  if (daNegare.length && !finito) {
    await api(env, "POST", `/sessions/${dati.sessione}/events`, {
      events: daNegare.map((id) => ({ type: "user.tool_confirmation", tool_use_id: id, result: "deny" })),
    }).catch(() => {});
  }
  return { messaggi, finito, fine, utente: utenti.size, valutazioni };
}

// --- officina: solo per chi ha OFFICINA_CHIAVE ---

function controllaOfficina(env, dati) {
  const pronta = env.OFFICINA_CHIAVE && String(env.OFFICINA_CHIAVE).length >= 32 && env.CORRETTORE_ID && env.OFFICINA_ENV_ID && env.GITHUB_TOKEN;
  if (!pronta) throw new Errore(403, "Officina non configurata");
  if (!uguali(String(dati.chiave || ""), env.OFFICINA_CHIAVE)) throw new Errore(403, "Chiave dell'officina non valida");
}

async function officinaAvvia(env, dati) {
  controllaOfficina(env, dati);
  const scheda = oscura(String(dati.scheda || "").slice(0, MAX_TESTO * 2)).trim();
  const report = oscura(String(dati.report || "").slice(0, MAX_FILE));
  if (!scheda) throw new Errore(400, "Incolla il testo della scheda");
  const titolo = oscura(String(dati.titolo || scheda.split("\n")[0])).slice(0, 80);

  const budget = String(parseInt(env.OFFICINA_BUDGET_CENT || "1500", 10) || 1500);
  const sessione = await api(env, "POST", "/sessions", {
    agent: env.CORRETTORE_ID,
    environment_id: env.OFFICINA_ENV_ID,
    title: `Officina - ${titolo}`,
    budget: { type: "limit", max_list_cost: { amount: budget, currency: "USD" } },
    resources: [
      {
        type: "github_repository",
        url: env.REPO_URL || "https://github.com/terrasmn-ai/anpr-webapp",
        authorization_token: env.GITHUB_TOKEN,
        mount_path: "/workspace/anpr-webapp",
      },
    ],
  });

  const parti = [`Scheda del supporto:\n${scheda}`];
  if (report) parti.push(`Report anomalie:\n<file>\n${report}\n</file>`);
  await api(env, "POST", `/sessions/${sessione.id}/events`, {
    events: [
      { type: "user.message", content: [{ type: "text", text: parti.join("\n\n") }] },
      {
        type: "user.define_outcome",
        description: "Dalla scheda e dal report anomalie qui sopra, arriva alla diagnosi e, se è un guasto del programma, a una patch provata, seguendo le tue istruzioni.",
        rubric: { type: "text", content: OBIETTIVO },
        max_iterations: 3,
      },
    ],
  });
  return { sessione: sessione.id, token: await permesso(env, sessione.id) };
}

async function officinaStato(env, dati) {
  controllaOfficina(env, dati);
  const s = await stato(env, dati);
  let file = [];
  if (s.finito) {
    const r = await api(env, "GET", `/files?scope_id=${encodeURIComponent(dati.sessione)}&limit=50`);
    file = (r.data || [])
      .filter((f) => f.downloadable !== false)
      .map((f) => ({ id: f.id, nome: f.filename, byte: f.size_bytes }));
  }
  return { ...s, file };
}

async function officinaFile(env, dati) {
  controllaOfficina(env, dati);
  await controllaFirma(env, dati.sessione, dati.token);
  if (typeof dati.id !== "string" || !/^[\w-]{4,100}$/.test(dati.id)) throw new Errore(400, "File non valido");
  // Il file deve appartenere a questa sessione.
  const r = await api(env, "GET", `/files?scope_id=${encodeURIComponent(dati.sessione)}&limit=50`);
  if (!(r.data || []).some((f) => f.id === dati.id)) throw new Errore(403, "File non di questa sessione");
  const testo = await api(env, "GET", `/files/${dati.id}/content`, null, { testo: true });
  if (testo.length > MAX_FILE_OFFICINA) throw new Errore(413, "File troppo grande: scaricalo dalla Console");
  return { contenuto: testo };
}

// --- HTTP ---

function cors(env) {
  return {
    "access-control-allow-origin": env.ORIGINE || "null",
    "access-control-allow-methods": "POST, OPTIONS",
    "access-control-allow-headers": "content-type",
    "access-control-max-age": "600",
    vary: "origin",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "strict-transport-security": "max-age=31536000",
  };
}

// Limite di richieste per indirizzo IP (binding "Rate limiting" di Cloudflare, se presente).
async function controllaLimite(limite, request) {
  if (!limite?.limit) return;
  const ip = request.headers.get("cf-connecting-ip") || "sconosciuto";
  const { success } = await limite.limit({ key: ip });
  if (!success) throw new Errore(429, "Troppe richieste: aspetta un minuto e riprova");
}

export default {
  async fetch(request, env) {
    const intestazioni = cors(env);
    if (request.method === "OPTIONS") return new Response(null, { headers: intestazioni });
    const json = (corpo, stato = 200) =>
      new Response(JSON.stringify(corpo), { status: stato, headers: { ...intestazioni, "content-type": "application/json" } });

    try {
      controllaConfigurazione(env);
      if (request.method !== "POST") return json({ errore: "Usare POST" }, 405);
      if (request.headers.get("origin") !== env.ORIGINE) return json({ errore: "Origine non ammessa" }, 403);
      if (!(request.headers.get("content-type") || "").startsWith("application/json")) return json({ errore: "Formato non ammesso" }, 415);
      const corpo = await request.text();
      if (corpo.length > MAX_CORPO) return json({ errore: "Richiesta troppo grande" }, 413);

      let dati;
      try {
        dati = JSON.parse(corpo);
      } catch {
        return json({ errore: "Richiesta non valida" }, 400);
      }
      const azioni = { avvia, rispondi, stato, officina_avvia: officinaAvvia, officina_stato: officinaStato, officina_file: officinaFile };
      const azione = Object.hasOwn(azioni, dati?.azione) ? azioni[dati.azione] : null;
      if (!azione) return json({ errore: "Azione sconosciuta" }, 400);
      // "stato" viene chiamato spesso dalla pagina: ha un limite a parte, più largo.
      await controllaLimite(dati.azione === "stato" || dati.azione === "officina_stato" ? env.LIMITE_STATO : env.LIMITE, request);
      return json(await azione(env, dati));
    } catch (err) {
      const stato = err instanceof Errore ? err.stato : 500;
      // Nei log solo il codice e un messaggio tecnico breve, mai licenze, testi o file.
      console.log(JSON.stringify({ evento: "errore", stato, messaggio: String(err.message).slice(0, 200) }));
      const pubblico = [400, 403, 413, 429].includes(stato) ? err.message : "Il servizio non risponde. Riprova tra poco o apri una scheda.";
      return json({ errore: pubblico }, stato);
    }
  },
};
