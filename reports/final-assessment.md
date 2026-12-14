# Valutazione indipendente di PolyFramework 0.1.0

**Lo sceglierei per un prototipo locale di consultazione con dati sintetici. Per un servizio multiutente rinvierei l’adozione.** I tre progetti si aprono nel browser e usano davvero entrambi gli SDK. Le funzioni essenziali di identità, caricamento e orchestrazione richieste restano incomplete. Riferimenti principali nella [matrice](tests.md), nel [registro](framework-issues.md) e nei [benchmark](benchmark.md).

1. **Applicazioni reali.** Possibili viste di consultazione, ricerche e calcoli sincroni. Nessuno dei tre casi soddisfa integralmente i requisiti transazionali o di riservatezza.
2. **Casi adatti.** Cataloghi locali, presentazione di report preesistenti e strumenti didattici con poche richieste sovrapposte. Le anteprime funzionano per file piccoli fidati.
3. **Casi meno adatti.** Checkout con identità, archivi riservati, import self-service, lavori lunghi e dashboard con più utenti contemporanei. Vedi PF-001, 003, 004 e 005.
4. **Trasparenza.** Il router uniforma la dichiarazione delle azioni. Ogni azione riceve stringhe del percorso e restituisce una vista. Nessuna API pubblica individuata per chiamare direttamente l’altro linguaggio. L’accesso indipendente al database non dimostra RPC.
5. **Codice infrastrutturale.** Si evitano un router per linguaggio e l’avvio manuale dei singoli processi. Dipendenze, schema, validazione, procedure locali e analisi sono a carico dell’app. Nessuna misura comparativa di righe o tempo risparmiato.
6. **Uso senza internals.** Possibile per entrambe le lingue con README generato e POLY_SDK_ROOT. Nessun accesso al codice interno necessario. Registrare il secondo worker richiede modifiche coordinate a manifest, controller e route.
7. **Documentazione.** La [guida pubblica](https://github.com/Cesare-S/PolyFramework-Releases) copre l’installazione. Il [manuale generato](../ecommerce/STARTER.md) chiarisce confini e roadmap. Non abbiamo trovato una politica dettagliata di saturazione, deadline e recupero.
8. **Rallentamenti.** Le restrizioni ambientali hanno richiesto permessi per rete e bind. Nel framework pesano le verifiche di registrazione all’avvio, i riavvii dopo modifiche e la diagnosi dei 503.
9. **Produzione.** Mancano nel percorso verificato sessioni, risposte HTTP complete, gestione dei file, job e una procedura di rilascio supportata. Restano da dimostrare disponibilità, osservabilità e arresto con richieste in corso.
10. **Rischi architetturali.** Il processo può servire PHP mentre Python resta indisponibile. Un controllo della sola home potrebbe quindi risultare positivo. Quattro richieste simultanee sul saluto rallentato hanno prodotto tre 503 in ciascuna delle tre prove. Il server è dichiaratamente di sviluppo.
11. **Vantaggi.** Binario versionato, SDK incorporati, esempio immediatamente eseguibile, spazio statico separato e viste con escaping. Tre porte configurabili senza collisioni nelle prove native.
12. **Svantaggi.** Contratto HTTP ridotto, assenza di RPC generale, necessità di preparare a parte gli import e recupero manuale nei casi osservati. Il 65,6% di errori con quattro client descrive soltanto il carico locale provato.
13. **Nuovi SDK.** Bassa priorità. Un altro linguaggio erediterebbe gli stessi limiti del contratto pubblico.
14. **Prossima release pubblica.** La 0.1.0 è già distribuita. Prima di ampliare il pubblico documenterei la semantica dei 503 e renderei verificabile il recupero dei worker. Distinguerei esplicitamente le route multilingue dalle chiamate tra linguaggi.
15. **Utilità distintiva.** Un solo comando avvia controller in due linguaggi e li presenta sotto lo stesso origin con viste comuni. Il vantaggio osservato è organizzativo. Mancano confronti controllati con stack tradizionali.
16. **Decisione.** Per un nuovo progetto con clienti, ordini o documenti privati richiederei prima una prova ripetibile di autenticazione, upload, recupero e capacità al carico atteso. Per una demo offline accetterei i limiti dichiarati con dati pubblicabili e riavvio controllato.

## Roadmap proposta in ordine di priorità

1. **Correzioni urgenti.** Rendere diagnosticabili timeout e crash, verificare la disponibilità per worker, specificare come ripristinare il servizio.
2. **Stabilizzazione del core.** Definire limiti di concorrenza, accodamento, cancellazione e spegnimento con richieste attive. Aggiungere i casi minimi del registro alle prove di regressione.
3. **Funzionalità necessarie.** Contratto completo per richieste e risposte, middleware, sessioni, CSRF, streaming di file e chiamate tipizzate con errori espliciti.
4. **Documentazione.** Pubblicare una matrice di capacità versionata, casi di saturazione e guida operativa per Docker, dipendenze native e aggiornamenti.
5. **Developer experience.** Generazione del secondo worker, controllo opzionale delle registrazioni, diagnostica correlata alla richiesta e ricarica locale.
6. **Ottimizzazioni.** Misurare throughput utile con pool limitati, memoria per worker e serializzazione di dataset. Ripetere con carichi più lunghi.
7. **Evoluzioni future.** Job persistenti con stato, deployment supportato e nuovi SDK dopo la stabilizzazione dei contratti.
