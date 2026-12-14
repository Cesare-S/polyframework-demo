# Matrice di verifica

Le prove riguardano il server di sviluppo. [Test finali](check.log), [Chromium](browser.log), [primo esperimento](probe-initial.log), [casi separati](probe.log), [ripetizione](probe-repeat.log). Il primo esperimento chiamava crash su un worker già indisponibile. Solo le ultime due esecuzioni isolano il crash. Lo script attuale riproduce la terza esecuzione.

|Area|Esito|Evidenza e perimetro|
|---|---|---|
|Installazione|Parziale|Installer ufficiale rieseguito su CLI preesistente con checksum corrispondente. Nessuna macchina vergine. Tre poly create distinti.|
|Avvio e collocazione|Superato|Tre processi simultanei, due worker per app, porte loopback 8081–8083. poly doctor e validate riusciti. Directory e DB distinti.|
|Docker|Superato dopo correzioni|Tre prove sequenziali con bind mount e UID/GID del proprietario, reti separate, un solo mapping loopback per app. Nessuna prova simultanea dei tre container.|
|Variabili e dipendenze|Superato|SDK trovato tramite POLY_SDK_ROOT, PATH dei due virtualenv, POLY_CONTAINER_HTTP del Dockerfile e UID Compose. Nessun segreto richiesto.|
|Arresto e segnali|Parziale|SIGTERM a riposo, exit 0 e riuso porte. Compose down completato. Drenaggio in corso non misurato.|
|Modifica codice|Superato con riavvio|La prova reload mostra original fino a riavvio manuale, quindi changed. Hot reload non previsto.|
|Registrazione e debug|Superato|Azione mancante accettata da validate, bloccata al dev con file e riga. PID su stderr. Eccezione ordinaria 500 generico e successivo 200. Causa non dettagliata nel log del probe.|
|Router → PHP e Python|Superato|Richieste consecutive sui due worker e viste con dati reali. Confermato che la mappa POST contiene solo il parametro di percorso.|
|PHP → Python e ritorno, concatenazione|Bloccato|PF-002. Chiamate dirette, serializzazione tipizzata, parametri RPC, errori e timeout tra linguaggi non eseguibili.|
|Tipi HTTP|Superato entro il contratto|Mappa vuota, Unicode, numeri, booleani, null, liste e oggetti come testo. Struttura annidata conservata come stringa. Parametro vuoto su /test/ dà 400. Nessuna deserializzazione implicita.|
|Grandi input|Parziale|8192 byte nel segmento accettati nel probe. 64 KiB e 1 MiB respinti con 431. Nessuna misura di upload tramite corpo.|
|Disconnessione|Superato nel caso breve|Client con timeout 100 ms su azione da 500 ms, successiva richiesta 200 dopo un secondo. Non stabilisce se il lavoro sia stato annullato.|
|Timeout e crash|Fallito per recupero automatico|Azione da 6 s, 504 poi 503. Uscita volontaria del processo di prova con codice 17, 503 anche dopo 5,6 s, PHP ancora 200. Ripristino manuale verificato. PF-004.|
|Concorrenza|Fallito per disponibilità|PF-005 e benchmark. Nessuna prova di scritture concorrenti degli ordini via web.|
|Browser|Superato|Chromium headless a 390 e 1280 px. Quantità e preventivo, ricerca e anteprima, filtro BI, 14 barre filtrate, download JSON, assenza di overflow orizzontale nelle pagine controllate.|
|SQL e XSS|Parziale|Query parametrizzate e caratteri letterali inclusi apostrofo e wildcard, escaping HTML di em, DOM tramite textContent. Test di regressione locali, nessun audit completo.|
|File e confini|Parziale|404 per file privati e percorsi non dichiarati. File corrotto respinto, input MIME non valido rifiutato. Nessuna route privata pubblicata. Nessuna scansione di rete.|
|Autenticazione, permessi, isolamento e CSRF|Bloccato o non applicabile|PF-001. Nessuna sessione, risorsa utente o mutazione HTTP. Download privato e upload HTTP non eseguibili.|
|Job e caching|Non eseguibile|Nessuna coda o API di caching individuata nel contratto consultato. Indicizzazione esplicita locale. Nessuna cache sostitutiva.|
|Produzione|Non eseguibile|Il materiale pubblico indica deployment in roadmap. Non valutati TLS, replica, continuità del servizio o protezione di dati reali.|
