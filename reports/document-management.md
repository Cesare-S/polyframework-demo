# Papertrail

PHP valida MIME e dimensioni, conserva file e metadati, ricerca testo e tag. Python con PyMuPDF 1.26.7 e dati inglesi Tesseract estrae testo, parole chiave e numero di pagine, classifica con regole e produce anteprime testuali e riepilogo. PDF, PNG e scansione hanno restituito Invoice 2026 Total EUR 450. Sette verifiche HTTP e quattro 404 superate.

## Ambito e installazione

Import e indicizzazione manuali locali, stati persistenti. Massimo 5 MB e 12 pagine, anteprima di 5000 caratteri. Parser su PDF corrotto e MIME README respinti. Il primo rifiuto PHP emetteva uno stack CLI, corretto nel comando applicativo e riprovato con uscita 2.

Upload, download privato e permessi bloccati da PF-001. Job asincroni assenti (PF-003). Per scelta manca la modifica dei tag da browser, il classificatore distingue solo Finance e General. Il virtualenv va attivato prima di poly dev. Sarebbe utile dichiarare limiti temporali per azione.

PF-001 blocca registrazione, autenticazione, sessioni e separazione per utente. PF-002 impedisce invocazioni dirette PHP ↔ Python. Nessuna credenziale o scrittura web privata. Scelta applicativa di limitare il sito a dati pubblici sintetici. Nessun altro framework web. Nessuna misura del tempo di sviluppo.

CLI, motore e SDK incorporati 0.1.0, PHP 8.4.27, Python 3.14.2, SQLite locale. Dipendenze e comandi di preparazione, avvio e test nel [README](../document-management/README.md). Il router Go invoca worker separati. PHP gestisce le pagine di consultazione, Python le analisi. I dati persistono in storage. Vedi [misure](benchmark.md) e [registro](framework-issues.md).

## Valutazione su 10

|Voce|Voto|Motivo|
|---|---|---|
|Installazione|8|Installer con versione e scaffold immediato. Runtime a carico del progetto.|
|Documentazione|7|Esempi dei due SDK e limiti espliciti. Manca una ricetta integrata per questo caso.|
|Developer experience|5|Secondo worker aggiunto manualmente, riavvio richiesto.|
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

Anteprima OCR p50 85,287 ms in serie, 9 risposte 503 su 10 a quattro client. Anteprima digitale 23 errori su 30. PF-005 riprodotto anche sullo starter. PF-004 riguarda il probe isolato. Test HTTP ripetuti in Docker e interfaccia provata a 390 e 1280 px. Vedi [matrice](tests.md) e [benchmark](benchmark.md).
