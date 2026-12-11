# Valutazione di PolyFramework 0.1.0 con PolyStock

PolyStock è un gestionale dimostrativo di magazzino, catalogo, fornitori e vendite. L'applicazione è stata generata e provata con la CLI pubblica 0.1.0, gli SDK incorporati e processi PHP e Python reali. Il progetto usa le rotte native, il rendering HTML con escaping, gli asset pubblici e la supervisione dei worker del motore Go. L'ambiente di verifica è riproducibile con Docker Compose e PostgreSQL.

## Risultato applicativo

| Area | Esito |
| --- | --- |
| Accesso | Registrazione con codice locale, login, logout, sessioni PHP, rotazione dell'identificativo, cookie HttpOnly/SameSite, controllo CSRF e limitazione dei tentativi. I membri registrati condividono un solo spazio di lavoro. |
| Catalogo e fornitori | Prodotti con SKU univoco, ricerca, filtri, ordinamento, paginazione, modifica e disattivazione. Contatti fornitori, associazione ai prodotti e consultazione del catalogo fornito. |
| Magazzino e vendite | Entrate, uscite, soglie, storico filtrabile, vendite con più righe e dettaglio. Il database aggiorna giacenza, vendita e movimenti in una transazione. Sono rifiutate le uscite che produrrebbero giacenze negative. Gli importi sono memorizzati in centesimi. |
| CSV e report | Upload multipart con limiti, anteprima, errori per riga, conferma monouso, registro importazioni, report vendite e magazzino ed esportazioni CSV/PDF. L'importazione storica lascia invariate le giacenze correnti. |
| Dashboard e analisi | Metriche da PostgreSQL, grafici Chart.js, classifiche, prodotti sotto soglia e suggerimenti. Python usa serie giornaliere, due finestre di quattro settimane e una soglia robusta per le anomalie. La vista indica quando lo storico è insufficiente. |
| Funzioni parziali | Sessioni, form, upload, download, risposte HTTP personalizzate e validazione funzionano nell'applicazione attraverso l'ingresso PHP. Le viste native ricevono un modello serializzato come stringa e JavaScript costruisce tabelle e form. Le previsioni sono aggiornate su richiesta. |
| Funzioni bloccate | Chiamata SDK diretta PHP → Python e chiamata Python → PHP nella versione 0.1.0. Il gateway instrada la richiesta dell'utente verso l'action Python. Python salva le previsioni e PHP le consulta in PostgreSQL. |
| Funzioni rinviate | Immagini prodotto, facoltative nel piano, e un ambiente di produzione con TLS e gestione operativa dei worker. |

Lo stack usa PHP 8.4/PDO, Python 3.13/Psycopg, PostgreSQL 17, HTML/CSS/JavaScript, Chart.js, FPDF, Compose, Composer e pip. Le statistiche usano la libreria standard Python. Il seed riproducibile contiene 50 prodotti, cinque categorie, dieci fornitori, vendite sintetiche su sei mesi e movimenti di stock.

## Evidenze e problemi

La suite applicativa verifica accesso, CSRF, persistenza, CRUD, vendite concorrenti, rollback, CSV multipart, pagina analytics Python, previsioni persistite e download binario. Il probe indipendente avvia entrambi i runtime e controlla input, output, timeout, disponibilità e arresto con il binario pubblico. I test unitari PHP e Python sono passati, così come la suite HTTP e il percorso browser Chromium per desktop e mobile. Dopo il riavvio di PostgreSQL, engine e gateway, l’utente di test ha effettuato nuovamente l’accesso e ritrovato il prodotto inserito e le previsioni salvate. Le mediane locali delle quattro pagine misurate sono comprese tra 33,9 e 41,9 ms su dieci richieste per pagina. L’aggiornamento delle previsioni ha richiesto 81,1 ms in una singola misura. I comandi e i limiti delle misure sono nel [registro dei test](test-results.md).

| ID | Gravità | Riscontro e intervento |
| --- | --- | --- |
| PF-01 | P1 | Le variabili PostgreSQL erano presenti nel processo `poly` e assenti nei worker. Rendere esplicita nella configurazione la consegna di variabili e segreti, quindi verificarla in `doctor`. Componenti: avvio worker, manifest, guida Docker. |
| PF-02 | P1 | Le action ricevono parametri di percorso. Query, form e multipart non arrivano al worker. Un risultato ad hoc che include status e header restituisce 500. Estendere il contratto web con richiesta strutturata, cookie, upload limitati, risposte binarie, redirect e hook prima del dispatch. Componenti: listener, protocollo, SDK. |
| PF-03 | P1 | Le rotte HTTP raggiungono entrambi i linguaggi. Il pacchetto pubblico non fornisce un client di chiamata tra worker. Implementare chiamate con permessi espliciti, valori JSON, limiti, deadline e regole per le chiamate annidate. Componenti: engine, dichiarazioni di accesso, protocollo, SDK. |
| PF-04 | P1 | Gli errori delle action restituiscono 500. Il messaggio dell’eccezione non compare nei log, mentre lo stderr esplicito è disponibile. A timeout il worker smette di servire anche le richieste successive. Aggiungere correlazione, salute del worker e una politica documentata per il recupero. Componenti: dispatcher, supervisore, log CLI, SDK. |
| PF-05 | P2 | Il progetto generato è monolinguaggio. Si devono configurare il secondo worker, la virtualenv, Compose, il driver DB e il runner dei test. Pubblicare un esempio misto verificato e aggiungere diagnostica sulle dipendenze in `doctor`. Componenti: scaffold, documentazione, CLI. |
| APP-01 | P1 | Nel primo avvio, permessi delle directory della sandbox incompatibili con l'UID non root del container. L'immagine normalizza lettura e attraversamento. Componenti: Dockerfile applicativo. |
| APP-02 | P2 | Una verifica di salute ha conteso lo slot PHP a una lettura. Il gateway gestisce due tentativi brevi per le letture che ricevono 503. Le scritture vengono inviate una sola volta. Componenti: Compose, ingresso PHP. |
| ENV-01/02/03 | P2 | DNS della sandbox, `poly` fuori dal PATH e socket Docker non accessibile dai comandi confinati. Il clone, il download verificato e le prove Docker sono stati eseguiti con accesso autorizzato. Problemi dell'ambiente di lavoro. |

La prima prova browser sull’host si è fermata per librerie di sistema mancanti. La verifica browser usa l'immagine Playwright con Chromium e le sue dipendenze. I dettagli dei tentativi, i risultati effettivi e i workaround sono documentati in [issues.md](issues.md), [workarounds.md](workarounds.md) e [documentation-gaps.md](documentation-gaps.md).

Nell'ambiente locale il database resta sul network Compose e il gateway pubblica esclusivamente su loopback. Le credenziali rimangono in configurazioni locali ignorate da Git. Il ticket di rendering contiene un segreto casuale e scade in venti secondi. Il database conserva il digest e il contesto, consumati atomicamente dal worker per la sola action autorizzata. Il gateway verifica i token CSRF, limita gli upload ed esegue l'escaping del CSV per aperture in fogli di calcolo. La verifica copre questi flussi locali. Produzione, isolamento multi-tenant e scansioni di sicurezza esterne sono fuori dal perimetro verificato.

## Roadmap proposta

1. **Bug da correggere immediatamente.** Nessun difetto del core è stato attribuito con certezza a un comportamento che 0.1.0 promette di supportare. Inserire subito test di regressione sul comportamento effettivo di isolamento, timeout e messaggistica, prima di cambiare i relativi contratti.
2. **Funzionalità indispensabili per la prossima iterazione web.** Configurazione esplicita dei worker, request/response strutturate e middleware. Validare con un form multipart, un download PDF con header e una route protetta, usando gli SDK pubblici. In parallelo, portare le chiamate PHP/Python bidirezionali a una prova con processi reali, una chiamata negata, un risultato annidato, limiti e timeout.
3. **Developer experience.** Collegare richiesta, action e worker nei log. Rendere diagnosticabili morte, occupazione e recupero. Fornire l'elenco delle rotte e un test HTTP iniziale. Arricchire lo scaffold con un percorso PHP/Python e Compose.
4. **Documentazione.** Pubblicare una tabella di input e output supportati per release. Aggiungere un esempio con database privato, una dipendenza per linguaggio, uno scenario di timeout e i passi per aggiornare il binario verificandone il digest. [Lacune documentali](documentation-gaps.md)
5. **Miglioramenti non urgenti.** Valutare comandi applicativi e generatori solo dopo altri casi reali. Composer, pip e script SQL hanno coperto la gestione delle dipendenze, seed e migrazioni dell'esperimento. [Richieste di funzionalità](feature-requests.md)

Per riprodurre PF-01 e PF-02, usare il [probe pubblico](../../tests/python/framework_probe.py) con il binario 0.1.0. Il probe mostra anche registrazione, gestione degli errori, disponibilità dei due processi, comportamento del timeout e limiti empirici del risultato. Per il caso applicativo usare Compose con un volume iniziale vuoto, caricare il seed e lanciare la [suite HTTP](../../tests/python/http_smoke.py), che verifica due acquisti concorrenti sulla stessa giacenza.

## Maturità

PolyFramework 0.1.0 è adatto a prototipi con rendering HTML e carichi locali, soprattutto quando linguaggi diversi possono possedere pagine e processi indipendenti. La CLI ha reso semplice creare uno scaffold e registrare i due worker. Le rotte esplicite, il rendering condiviso e l’isolamento di un worker occupato hanno funzionato nel progetto reale. Per questo gestionale, però, le attività quotidiane sul web hanno richiesto un ingresso PHP, una strategia applicativa per i segreti, un contratto di rendering su stringa e test esterni alla CLI. La divisione tra logica commerciale in PHP e analisi in Python è concreta e verificata. La potenzialità di comporle nella stessa transazione o risposta tramite RPC resta da dimostrare. Senza un contratto HTTP più ampio e un percorso documentato per configurazione, diagnostica e recupero dei worker, la versione è ancora una base sperimentale per un'applicazione commerciale in esercizio.
