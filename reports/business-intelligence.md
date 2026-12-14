# Metric Studio

PHP presenta dataset, controlli per i filtri e storico. Python usa openpyxl 3.1.5, csv, Decimal e statistics per import, normalizzazione e aggregazione. CSV e XLSX equivalenti, 404695 centesimi, anomalia del 12 febbraio oltre due deviazioni standard, previsione 12510 centesimi dalla media delle ultime sette giornate. Cinque importi non validi respinti. Sette prove HTTP e quattro 404 superate.

## Ambito e installazione

Grafico, filtri per data e categoria, KPI e download JSON lato browser. Python persiste snapshot all’import locale per mantenere atomiche le scritture senza chiamate PHP. PHP consulta lo storico, che non registra ogni filtro. Limiti applicativi di 100000 righe e 10 MB. Totale serializzato come stringa, visualizzazione JS con possibile arrotondamento per importi molto grandi.

Upload e storico privato bloccati da PF-001. Nessuna modifica o cancellazione dataset via browser. Nessuna cache documentata nel materiale consultato. Consigliato supportare dataset tipizzati e risultati paginati.

PF-001 blocca registrazione, autenticazione, sessioni e separazione per utente. PF-002 impedisce invocazioni dirette PHP ↔ Python. Nessuna credenziale o scrittura web privata. Scelta applicativa di limitare il sito a dati pubblici sintetici. Nessun altro framework web. Nessuna misura del tempo di sviluppo.

CLI, motore e SDK incorporati 0.1.0, PHP 8.4.27, Python 3.14.2, SQLite locale. Dipendenze e comandi di preparazione, avvio e test nel [README](../business-intelligence/README.md). Il router Go invoca worker separati. PHP gestisce le pagine di consultazione, Python le analisi. I dati persistono in storage. Vedi [misure](benchmark.md) e [registro](framework-issues.md).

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

Report p50 0,991 ms in serie, 68 risposte 503 su 100 a quattro client. Il calcolo isolato su 100000 righe ha mediana 351,204 ms. PF-005 riprodotto anche sullo starter. PF-004 riguarda il probe isolato. Test HTTP ripetuti in Docker e interfaccia provata a 390 e 1280 px. Vedi [matrice](tests.md) e [benchmark](benchmark.md).
