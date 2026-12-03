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
// Vedi supporto/GUIDA.md.

const API = "https://api.anthropic.com/v1";
const MAX_FILE = 200_000; // caratteri del file del problema
const MAX_TESTO = 4_000; // caratteri di un messaggio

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

async function api(env, metodo, percorso, corpo) {
  const r = await fetch(API + percorso, {
    method: metodo,
    headers: headersApi(env),
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  const testo = await r.text();
  if (!r.ok) throw new Errore(502, `API ${r.status}: ${testo.slice(0, 300)}`);
  return testo ? JSON.parse(testo) : {};
}

class Errore extends Error {
  constructor(stato, messaggio) {
    super(messaggio);
    this.stato = stato;
  }
}

// --- firma della sessione: chi non ha aperto la sessione non può leggerla ---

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

async function controllaFirma(env, sessione, token) {
  if (typeof sessione !== "string" || !/^[\w-]{4,100}$/.test(sessione)) throw new Errore(400, "Sessione non valida");
  const attesa = await firma(env, sessione);
  if (typeof token !== "string" || token.length !== attesa.length) throw new Errore(403, "Sessione non riconosciuta");
  let diff = 0;
  for (let i = 0; i < attesa.length; i++) diff |= attesa.charCodeAt(i) ^ token.charCodeAt(i);
  if (diff !== 0) throw new Errore(403, "Sessione non riconosciuta");
}

function controllaLicenza(env, licenza) {
  const ammesse = String(env.LICENZE || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  if (!licenza || !ammesse.includes(String(licenza).trim())) {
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

  return { sessione: sessione.id, token: await firma(env, sessione.id) };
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
  await invia(env, dati.sessione, testo);
  return { ok: true };
}

// Legge tutti gli eventi della sessione e restituisce i messaggi dell'agente
// e se il suo turno è finito.
async function stato(env, dati) {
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
  if (daNegare.length && !finito) {
    await api(env, "POST", `/sessions/${dati.sessione}/events`, {
      events: daNegare.map((id) => ({ type: "user.tool_confirmation", tool_use_id: id, result: "deny" })),
    }).catch(() => {});
  }
  return { messaggi, finito, fine, utente: utenti.size };
}

// --- HTTP ---

function cors(env) {
  return {
    "access-control-allow-origin": env.ORIGINE || "*",
    "access-control-allow-methods": "POST, OPTIONS",
    "access-control-allow-headers": "content-type",
    vary: "origin",
  };
}

export default {
  async fetch(request, env) {
    const intestazioni = cors(env);
    if (request.method === "OPTIONS") return new Response(null, { headers: intestazioni });
    const json = (corpo, stato = 200) =>
      new Response(JSON.stringify(corpo), { status: stato, headers: { ...intestazioni, "content-type": "application/json" } });

    if (request.method !== "POST") return json({ errore: "Usare POST" }, 405);
    if (env.ORIGINE && request.headers.get("origin") !== env.ORIGINE) return json({ errore: "Origine non ammessa" }, 403);

    try {
      const dati = await request.json();
      const azioni = { avvia, rispondi, stato };
      const azione = azioni[dati.azione];
      if (!azione) return json({ errore: "Azione sconosciuta" }, 400);
      return json(await azione(env, dati));
    } catch (err) {
      const stato = err instanceof Errore ? err.stato : 500;
      // Il dettaglio resta nei log del Worker; alla pagina va un messaggio semplice.
      console.log("errore", stato, err.message);
      const pubblico = stato === 403 || stato === 400 ? err.message : "Il servizio non risponde. Riprova tra poco o apri una scheda.";
      return json({ errore: pubblico }, stato);
    }
  },
};
