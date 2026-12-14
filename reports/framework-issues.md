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

poly validate OK, risposta Welcome, Mario! Anche GET /greet/Mario?name=Alice mostra Mario. In probe-repeat.log la stampa completa del parametro mostra solo value 42, senza query, cookie o corpo. Vedi README generato, Current capabilities.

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
## PF-004 — Worker non disponibile dopo guasto o timeout

### Applicazione

Probe isolato, rischio trasversale

### Categoria

Affidabilità / possibile bug

### Gravità

High

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Analisi lente o interrotte

### Comportamento atteso

Servizio disponibile per la richiesta successiva o politica di recupero esplicita.

### Comportamento effettivo

Dopo timeout o uscita del processo le richieste successive osservate danno 503. Il resto del sito può restare raggiungibile.

### Procedura di riproduzione

python3 reports/probe.py su porta 8098. Ogni prova isolata usa poly dev e il solo SDK pubblico.

### Evidenze

probe.log riporta slow 504 poi 503, crash 503 e restart 503. PHP Alive 200. Un’eccezione ordinaria dà 500 poi 200.

### Tentativi effettuati

Riavvio manuale poly dev, successivo manual 200. Nessuna garanzia pubblica di riavvio automatico trovata.

### Impatto sullo sviluppo

Indisponibilità parziale potenzialmente silenziosa durante OCR o BI. In produzione rischio di interruzione fino a intervento.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Documentare deadline, loggare la causa e offrire riavvio limitato e stato dei singoli worker.

### Stato

Confermato nella finestra osservata, durata ulteriore da verificare

### Frequenza e confidenza

Due prove indipendenti per crash e timeout, 503 anche a 5,6 s dal crash nella seconda, alta sugli status. Nessuna inferenza sulla causa interna.

## PF-005 — Risposte 503 sotto concorrenza modesta

### Applicazione

Tutte

### Categoria

Prestazioni / limitazione architetturale

### Gravità

High

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Quattro client chiamano lo stesso worker

### Comportamento atteso

Accodamento breve o saturazione documentata.

### Comportamento effettivo

256 risposte 503 su 390 con quattro client, nessuna su 390 seriali.

### Procedura di riproduzione

python3 reports/bench.py dopo i seed. Caso diretto in reports/contention.py.

### Evidenze

raw.json e bench.log. Anteprima OCR 9 errori su 10 a concorrenza quattro.

### Tentativi effettuati

Un solo client per confronto. Il README descrive una chiamata alla volta per worker.

### Impatto sullo sviluppo

Una dashboard può risultare indisponibile a più utenti. Rischio elevato di errori nei picchi.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Documentare 503 e offrire coda limitata con controlli di capacità e pool per namespace.

### Stato

Confermato sul server dev, nessuna conclusione su altri ambienti

### Frequenza e confidenza

Sei gruppi su sei a quattro client. Alta sui risultati osservati.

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



## PF-006 — Restrizioni del workspace

### Applicazione

Tutte

### Categoria

Ambiente / configurazione

### Gravità

Medium

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Installazione e test nativi

### Comportamento atteso

Accesso a rete, Git e porte locali.

### Comportamento effettivo

Sandbox con file Git in sola lettura, DNS e socket non disponibili.

### Procedura di riproduzione

Nel workspace limitato eseguire poly dev, docker ps, pip install -r requirements.txt.

### Evidenze

socket: operation not permitted, .git/index.lock read-only, risoluzione DNS fallita. pip non trovava pacchetti.

### Tentativi effettuati

Esecuzione autorizzata fuori sandbox, installer ufficiale con POLY_VERSION=0.1.0, dipendenze in virtualenv.

### Impatto sullo sviluppo

Richiede permessi per installazione e prove. Nessun impatto dimostrato sull’utente o sul runtime in produzione.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Documentare prerequisiti ambientali e test di bind.

### Stato

Risolto nell’ambiente autorizzato

### Frequenza e confidenza

Osservato per entrambi i virtualenv e due bind. Alta, problema ambientale.

## PF-007 — Configurazione Docker delle demo

### Applicazione

Tutte

### Categoria

Errore applicativo / configurazione

### Gravità

Medium

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Aggiunta delle dipendenze ai Dockerfile generati

### Comportamento atteso

Container raggiungibili.

### Comportamento effettivo

Comando apt alterato erroneamente in fase di editing e singola lettura troppo anticipata.

### Procedura di riproduzione

Vedere reports/initial-errors.log per la riga originaria di ecommerce. Per il secondo caso interrogare document-management due secondi dopo compose up.

### Evidenze

Exit 127 sulla build ecommerce, curl 56 nel primo avvio documenti.

### Tentativi effettuati

Corretta riga nei Dockerfile applicativi, aggiunti tentativi di connessione. Prove ripetute con docker.sh.

### Impatto sullo sviluppo

Build fallita e falso negativo sulla disponibilità. Un controllo prematuro può fermare un deploy.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Attendere la disponibilità HTTP prima dei test.

### Stato

Risolto nei progetti, nessuna modifica al framework

### Frequenza e confidenza

Un errore per tipo, poi tre prove superate. Alta sulla build, media sulla tempistica del reset.
# P3 — Low

## PF-008 — Messaggio CLI per MIME non valido

### Applicazione

Documenti

### Categoria

Errore applicativo

### Gravità

Low

### Versioni

PolyFramework e SDK inclusi 0.1.0 su Linux amd64

### Contesto

Import PHP

### Comportamento atteso

Errore breve per input non valido.

### Comportamento effettivo

Inizialmente stack CLI per eccezione non gestita.

### Procedura di riproduzione

php config/import.php README.md nel progetto documenti al commit 4a3f268.

### Evidenze

Uncaught InvalidArgumentException: Unsupported file or size in library.php:12.

### Tentativi effettuati

Gestita eccezione nel comando e ripetuta prova. Messaggio breve e uscita 2.

### Impatto sullo sviluppo

Rumore nei log del terminale. Nessuna esposizione HTTP osservata.

### Tempo perso

Non rilevato

### Workaround ufficiale

Nessuno identificato.

### Miglioramento proposto

Mantenere validazione ed errori separati dal rendering.

### Stato

Risolto nel progetto

### Frequenza e confidenza

Una prova iniziale e una dopo la modifica, alta.
