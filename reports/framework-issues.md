# Registro consolidato

P0 — Nessun difetto critico confermato.

# P1 — High

## PF-001 — Input HTTP limitato al percorso

### Applicazione

Tutte

### Categoria

Limitazione architetturale

### Gravità

High

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Login, carrello e file

### Comportamento atteso

Leggere corpo, cookie e intestazioni, impostare sessioni.

### Comportamento effettivo

Gli SDK documentano solo parametri stringa e viste. POST è dichiarabile.

### Procedura di riproduzione

poly create probe, aggiungere POST /submit/{name} call greeting.show in routes/web.poly, poly dev, curl -d name=Alice http://127.0.0.1:8080/submit/Mario

### Evidenze

poly validate OK, risposta Welcome, Mario! Anche GET /greet/Mario?name=Alice mostra Mario. La prova del saluto da sola non esclude altri campi. Vedi README generato, Current capabilities.

### Tentativi effettuati

Route POST esplicita, /docs e AGENTS.md.

### Impatto sullo sviluppo

Impossibile offrire flussi privati, upload e download controllati. Credenziali negli URL rischierebbero esposizione. Nessun dato sensibile ammesso.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Richieste tipizzate, multipart con limiti, cookie, risposte binarie e middleware.

### Stato

Bloccante per le funzioni private, limite documentato

### Frequenza e confidenza

1/1 probe, alta sul contratto pubblico.

## PF-002 — Nessun client RPC pubblico

### Applicazione

Tutte

### Categoria

Funzionalità mancante

### Gravità

High

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Analisi da controller PHP

### Comportamento atteso

Invocare un servizio Python e ricevere risultati strutturati.

### Comportamento effettivo

Sono documentate azioni sincrone invocate dal router. General calls è nella roadmap.

### Procedura di riproduzione

poly create probe, leggere README.md e AGENTS.md, confrontare le registrazioni serve.

### Evidenze

AGENTS.md indica no general RPC client. Una chiamata minima non è esprimibile.

### Tentativi effettuati

Verifica delle due API di registrazione e della guida /docs.

### Impatto sullo sviluppo

Servono pagine autonome. Nessuna orchestrazione di checkout, OCR o analisi da PHP. Affidabilità RPC ignota in produzione.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Client con schema, errori, timeout e cancellazione.

### Stato

Bloccante, limite dichiarato

### Frequenza e confidenza

Tre progetti, stesso contratto SDK
# P2 — Medium

## PF-003 — Elaborazioni sincrone

### Applicazione

Documenti e BI

### Categoria

Limitazione architetturale

### Gravità

Medium

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

OCR e aggregazioni

### Comportamento atteso

Elaborazioni lunghe con avanzamento.

### Comportamento effettivo

Una chiamata per worker, code ed eventi assenti.

### Procedura di riproduzione

poly create probe e leggere Current capabilities nel README.

### Evidenze

Each worker handles one call at a time. Prova di carico nel benchmark.

### Tentativi effettuati

Indicizzazione locale esplicita, anteprima sincrona.

### Impatto sullo sviluppo

Concorrenza limitata sullo stesso worker. Potenziale attesa dell’utente. Nessun recupero automatico dei lavori garantito.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Definire job persistenti, timeout e cancellazione.

### Stato

Confermato sul contratto pubblico

### Frequenza e confidenza

Alta sulla documentazione, capacità da misurare per installazione
