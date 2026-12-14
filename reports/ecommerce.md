# Field Supply

Catalogo e filtri per nome o categoria, disponibilità e preventivo PHP in centesimi. Python raggruppa le righe per venduto e calcola co-acquisti per il primo cliente. Verificati 184,50 € per 1x2,2x1 e Map case al primo posto. Superati test PHP su acquisto e rollback per stock insufficiente, otto casi HTTP e quattro 404.

## Ambito e installazione

Carrello volatile per pagina. Ordini transazionali eseguiti nel seed e nei test. Il checkout web è un preventivo dimostrativo senza pagamento. Dashboard vendite pubblica sui soli esempi.

Storico personale, amministrazione protetta, gestione web prodotti e conferma ordini bloccati da PF-001. Non implementati per scelta il mantenimento del carrello fra ricerche e un pannello di modifica locale. Utile una API sessioni e CSRF.

PF-001 blocca registrazione, autenticazione, sessioni e separazione per utente. PF-002 impedisce invocazioni dirette PHP ↔ Python. Nessuna credenziale o scrittura web privata. Scelta applicativa di limitare il sito a dati pubblici sintetici. Nessun altro framework web. Nessuna misura del tempo di sviluppo.

CLI, motore e SDK incorporati 0.1.0, PHP 8.4.27, Python 3.14.2, SQLite locale. Dipendenze e comandi di preparazione, avvio e test nel [README](../ecommerce/README.md). Il router Go invoca worker separati. PHP gestisce le pagine di consultazione, Python le analisi. I dati persistono in storage. Vedi [misure](benchmark.md) e [registro](framework-issues.md).

## Valutazione su 10

|Voce|Voto|Motivo|
|---|---|---|
|Installazione|8|Installer con versione e scaffold immediato. Runtime a carico del progetto.|
|Documentazione|7|Esempi dei due SDK e limiti espliciti. Manca una ricetta integrata per questo caso.|
|Developer experience|6|Secondo worker aggiunto manualmente, riavvio richiesto.|
|Organizzazione|8|Controller e servizi separati, asset e storage distinti.|
|Interoperabilità|3|Due runtime dietro lo stesso router, nessuna chiamata diretta.|
|Debugging|6|PID e stderr disponibili, avviso Xdebug locale estraneo alle richieste.|
|Gestione errori|6|Validazione statica e 404 utili. Errori di dominio mostrati in viste HTML con stato 200.|
|Affidabilità|3|Errori 503 riprodotti in concorrenza. Il probe separato richiede riavvio dopo un crash.|
|Prestazioni|N/A|Campione esplorativo senza obiettivo di servizio.|
|Sicurezza|N/A|Sito pubblico senza verifica di identità.|
|Estensibilità|6|Librerie native utilizzabili entro il contratto delle viste.|
|Deployment locale|6|Compose verificato dopo adattamento di dipendenze e porte. Produzione N/A.|

Valutazione complessiva parziale. Dare priorità al contratto HTTP e alle chiamate tipizzate prima di introdurre dati reali.

## Verifica trasversale

Catalogo p50 0,989 ms in serie, 66 risposte 503 su 100 a quattro client. La pagina vendite ha dato 68 errori su 100. PF-005 riprodotto anche sullo starter. PF-004 riguarda il probe isolato. Test HTTP ripetuti in Docker e interfaccia provata a 390 e 1280 px. Vedi [matrice](tests.md) e [benchmark](benchmark.md).
