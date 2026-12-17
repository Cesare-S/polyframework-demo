# PolyFramework 0.2.0 · seconda validazione indipendente

**Decisione consigliata**. Procedere con prototipi locali su dati sintetici e worker fidati. Prima di un impiego con dati riservati o denaro serve chiudere il rischio di operazioni accettate senza una conferma recuperabile. Nel checkout ho riprodotto sia un 504 con ordine già registrato sia un 503 con job già eseguito. L’applicazione evita un secondo acquisto a parità di chiave. Quando manca il collegamento al job, la ricevuta può richiedere intervento manuale.

|Applicazione aggiornata|Report e prove principali|
|---|---|
|[Field Supply](ecommerce/README.md)|[Ordini, transazioni, idempotenza e ricevute](ecommerce.md)|
|[Papertrail](document-management/README.md)|[Upload, OCR, permessi e recupero dei worker](document-management.md)|
|[Metric Studio](business-intelligence/README.md)|[Import, statistiche, CSV, carico e persistenza](business-intelligence.md)|

[Metodo e riproduzione](metodo.md) · [API](API.md) · [Problemi e classificazioni](problemi.md) · [Benchmark](benchmark.md) · [Prove prolungate](durata.md) · [Registro di esecuzione](registro.md)

## Aggiornamento e retrocompatibilità

La [release pubblica v0.2.0](https://github.com/Cesare-S/PolyFramework-Releases/releases/tag/v0.2.0) è disponibile. L’installer ufficiale ha aggiornato una copia 0.1.0 anche senza pin. Verificati versione dichiarata, digest Linux amd64 f777317a…faf5413, banner del core servente, file SDK PHP e Python rilevati da doctor e comportamento delle nuove API. [Installazione](compat/upgrade.log), [metadati](compat/release.json), [avvii](compat/check.log), [container](final/containers.log). Le versioni SDK sono quelle incorporate nelle due distribuzioni. Non è stato osservato un numero indipendente.

L’aggiornamento nativo è riuscito senza riscrivere i progetti. Nessuna modifica obbligatoria di route, codice o schema preesistente per eseguire le vecchie funzioni. I Dockerfile avevano versioni e digest fissati. Aggiornati esplicitamente con binari e licenze ufficiali, inclusa jobs.txt in .dockerignore. Verificata anche [build senza binario in cache nel progetto](final/docker-fallback.log). I volumi separati e i cambiamenti del manifest servono all’adozione delle nuove funzioni.

Linux x86-64, Xeon Platinum 8370C, due CPU visibili, circa 7,8 GiB di RAM, PHP CLI 8.4.27 con Xdebug, Python 3.14.2, Node 24, Docker 29.9.2 e Compose 5.6.1. Il debugger ha segnalato assenza del client. Lo sviluppo locale non usa un debugger collegato. Permessi aggiuntivi per DNS, listener e daemon. [Ambiente iniziale](baseline/env.log), [aggiornato](compat/env.log), [Docker](compat/docker-version.log).

Sono passati [test funzionali originali 0.1](baseline/check.log), [compatibilità 0.2](compat/check.log) e [test finali](final/check.log), con prove Chromium a due larghezze e [nuova area privata](final/private-browser.log). Nessuna regressione funzionale osservata nei casi originari nativi. Nel nuovo giro Docker 0.1 una registrazione OCR ha superato la deadline, episodio non osservato nella prova corrispondente 0.2. Il probe negativo con action non registrata continua a fallire correttamente a dev, dopo validate favorevole. Il reload manuale e le route call limitate al percorso rimangono invariati.

## Risposte sui cinque problemi

|ID|Stato|Motivazione sintetica|
|---|---|---|
|PF-001|Risolto e verificato|Con http, input completi provati, middleware prima e dopo, JSON, upload, download, cookie e header. [Contratto](final/contract.log)|
|PF-002|Risolto e verificato|Callback PHP → Python → PHP, funzioni private e byte arbitrari verificati. L’array associativo PHP di ritorno richiede attenzione. [Audit](final/archive.log)|
|PF-003|Risolto e verificato|Job persistenti, differimento, progressi, cancellazioni e retry osservati. Rimangono esiti incerti sulle interruzioni. [Processore](final/processor.log)|
|PF-004|Risolto e verificato|Rimpiazzo dopo crash e dopo deadline, con una finestra di indisponibilità. [Guasti](final/recovery.log) e [timeout](final/timeout.log)|
|PF-005|Parzialmente risolto|Scenario moderato recuperato, ancora 503 con raffiche e pool finiti. La capacità di regolare l’attesa non è stata accertata. [Misure](benchmark.md)|

Le classificazioni separano i difetti storici dai limiti fisici, dall’ambiente e dagli errori applicativi. [Registro completo](problemi.md) con PF-006…008 e V-01…09.

## Risultati operativi

* Con quattro richieste concorrenti sul saluto da 300 ms, nove 503 su dodici sulla 0.1.0 e zero sulla 0.2.0. Nel benchmark HTTP originale a concorrenza quattro, 269 errori su 390 prima e zero su 390 dopo, a codice invariato. Esempio sul catalogo, p95 da 6,11 a 5,51 ms e risposte utili da 414 a 1.312 al secondo. L’OCR a concorrenza quattro passa da nove rifiuti su dieci a dieci successi, con p95 da 204 a 557 ms. Attendere richieste effettivamente servite costa più di respingerle subito.
* Con callback e ordini concorrenti fino a 64 client, su 128 richieste dell’ultima raffica i rifiuti sono stati 84, 68 e 52 con pool rispettivamente predefiniti, da quattro e da otto per linguaggio. Nessun ordine mancante fra gli accettati né associato alle chiavi respinte in queste raffiche. Le prove separate sui guasti dimostrano che lo status da solo non certifica l’assenza di effetti. [Dati](final/saturation.log).
* Su BI i job da 30,095, 60,102 e 300,242 s hanno restituito il medesimo CSV corretto. Osservati 37 ulteriori job completati e 552 risposte HTTP 200 durante le misure. Con due job lunghi e quattro worker Python, i job brevi sono rimasti in coda finché non si è liberato uno slot. Le richieste HTTP campionate sono rimaste servibili. [Equità](final/fairness.log).
* Un job cancellato prima dell’avvio ha avuto zero tentativi. I job attivi interrotti hanno riportato outcome_unknown. Quelli in attesa e gli output già pubblicati sono sopravvissuti agli arresti del core provati. In tutti e tre i container, checksum e accesso autenticato hanno superato riavvio e ricreazione mantenendo il volume. L’esecuzione di poly jobs richiede il rilascio del proprietario corrente della coda.
* [Consumi e durata](durata.md). In oltre 1.800 secondi per applicazione, 21.576 richieste di controllo con risposta 200 e 1.079 job con download verificato nella serie definitiva. Papertrail ha raggiunto 1.148,6 MiB di RSS aggregata campionata e 543,55 MiB finali di storage. Le istanze costano memoria anche a riposo. Nel benchmark del catalogo a concorrenza quattro la RSS aggregata è passata da 55,6 MiB nella prova di compatibilità a 190,5 MiB con pool e job. Il secondo dato riflette anche modifiche applicative e carico concorrente. Le prove da 30 minuti hanno frequenza controllata. Le raffiche di saturazione sono separate. Non sono stime di capacità di produzione.

## Esperienza di sviluppo e giudizio finale

La CLI unica, l’avvio ripetibile, i PID e i log di ammissione facilitano l’analisi. I vecchi workaround di solo percorso, import esclusivamente locale, download via browser e avvio manuale dopo crash non sono più necessari nei nuovi flussi. Rimangono disponibili i comandi locali per i seed. La separazione PHP per HTTP e transazioni, Python per calcolo e documenti è risultata praticabile anche per dati binari reali.

Il materiale della distribuzione e lo starter spiegano bene il passaggio iniziale. Sono serviti esperimenti su firme pubbliche, opzioni dei job, risultati object in PHP, limiti dei pool, significato degli errori numerici e accesso alle risorse. Non ho trovato una guida operativa completa per inventario, riconciliazione e pulizia dei job. Il tempo dei test compare nei log. Non è stato misurato separatamente il tempo perso per singola difficoltà. I passaggi più costosi sono stati le ripetizioni dopo errori di download, la gestione del lock e la verifica dei riavvii.

SQLite, PyMuPDF, dati OCR e openpyxl sono dipendenze applicative. L’indice per proprietario e l’archivio privato sono responsabilità aggiuntive per autorizzazione, storico e rielaborazione. Non ci sono code parallele, proxy correttivi o SDK modificati. Il download materializza i byte in memoria. Gli input sono limitati. Un indice locale non offre atomicità distribuita con la coda.

**Conclusione operativa**. Le funzioni bloccate sono ora in larga parte implementabili. La comunicazione fra linguaggi ha sostenuto calcoli e trasferimenti concreti. La persistenza è risultata affidabile per dati già pubblicati e job in attesa nelle prove svolte. Il recupero automatico è utile, ma dopo una perdita del worker o della conferma bisogna riconciliare gli effetti. Il sistema ha mantenuto gli invarianti di stock nel carico osservato, con rifiuti sotto pressione. Pool finiti, un solo proprietario dello storage e assenza di replay automatico sono compromessi accettabili per un ambiente locale se dichiarati e gestiti.

Prima della produzione rimangono da affrontare job orfani, amministrazione e riconciliazione, limiti prima del buffering, controllo dell’accesso e delle quote, log diagnostici, backup e ripristino. Le demo usano credenziali locali, nessun TLS o rate limiting applicativo, nessuna sandbox dei parser e nessun pagamento. Non verificati distribuzione multi-host, guasti del disco, perdita di alimentazione, migrazioni fra versioni future dello storage, isolamento ostile, sicurezza esaustiva, streaming, durata di giorni o garanzie di equità. Le prove non dimostrano exactly-once né disponibilità continua.
