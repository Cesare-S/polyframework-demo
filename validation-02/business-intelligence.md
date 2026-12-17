# Metric Studio · seconda validazione

**Esito**. Import privato, aggregazione asincrona e CSV verificati con un controllo indipendente su 100.000 righe. I job in coda sopravvivono ai riavvii provati. Per i job in esecuzione interrotti occorre decidere se rilanciare il calcolo.

## Funzioni e separazione

Il [primo giro](../reports/business-intelligence.md) richiedeva import locale e download JSON dal browser. I dati dimostrativi, il grafico e lo storico esistenti continuano a funzionare [senza modifiche nella prova di compatibilità](compat/browser.log). Con 0.2.0 PHP riceve CSV o XLSX, autorizza accesso, conserva i byte dell’originale e gestisce gli ID dei job. Il codice Python esistente normalizza i dati e calcola KPI, media per giorno attivo, deviazione standard della popolazione, previsione e anomalie. La nuova elaborazione applica categoria e intervallo temporale e restituisce via risorsa binaria un CSV giornaliero. Il controllo audit invia i byte via RPC a Python e conferma l’identità del dataset richiamando PHP. Nessun broker, server dati o servizio web aggiuntivo. [Avvio](business-intelligence/README.md) e [API](API.md).

## Correttezza

Le fixture CSV e XLSX da 28 giornate hanno dato 404.695 centesimi, previsione 12.510 e giorno anomalo 12 febbraio. Il filtro del solo primo febbraio ha dato 10.110 centesimi. Nell’[archivio privato](final/archive.log) download dell’originale, audit e nuovo calcolo sono concordi. Il CSV non valido con NaN è fallito al secondo tentativo. Il client riceve un codice sintetico handler. L’errore non identifica la riga.

|Righe generate|Byte CSV|Totale atteso e osservato in centesimi dopo filtro retail|Secondi osservati|
|---:|---:|---:|---:|
|100|2.437|692.000|0,27|
|10.000|244.332|119.510.000|0,61|
|100.000|2.443.332|1.199.510.000|1,76|

Il [test](tests/functional.py) genera categorie trade e retail, date e prezzi in centesimi. Accumula direttamente i valori interi attesi prima della serializzazione. Confronta tutte le coppie data/importo esportate, conteggio, totale e dispersione calcolata dalla formula della varianza. Non importa le funzioni del servizio. Tempi inclusivi di polling e controlli dei permessi, singole osservazioni [nel log](final/functional.log).

## Esecuzione operativa

* [Job lunghi](final/long.log). Su 10.000 righe, ripetizioni complete dell’aggregazione con confronto al primo risultato durante l’intervallo richiesto. Tempi misurati da started_ms a finished_ms pari a 30,095, 60,102 e 300,242 s. Rispettivamente 16.431, 22.787 e 80.347 passaggi, 58.079.500 centesimi e stesso SHA-256 del CSV. È una prova di calcolo ripetuto a tempo, non una singola elaborazione di centinaia di milioni di righe distinte. I campioni di avanzamento sono cresciuti. Il valore finale registrato è 98, perciò l’interfaccia usa lo stato terminale.
* 184 gruppi da tre richieste concorrenti a home, ping RPC e report hanno ricevuto 552 risposte 200. Altri 37 job brevi hanno terminato durante le tre prove. Le cancellazioni in corso hanno dato outcome_unknown con cancelled_during_execution. Nella [prima variante](final/pre-archive/long.log) rimaneva una directory temporanea aggiuntiva per ogni interruzione. L’input ora passa direttamente al parser in memoria e i successivi campionamenti non mostrano quei residui.
* [Concorrenza](final/fairness.log). Con due istanze Python, al campionamento un job lungo era attivo e l’altro in attesa. Con quattro erano entrambi attivi. Tre job brevi attendevano in entrambe le configurazioni e hanno terminato dopo lo sblocco. Le richieste HTTP campionate sono rimaste disponibili. La prova non stabilisce un limite massimo di attesa o una garanzia di equità.
* [Guasti](final/recovery.log). Il worker di calcolo è stato identificato tramite incremento CPU. Dopo kill il tentativo risulta execution_lost. Dopo kill del core risulta interrupted. Stop ordinario durante il lavoro ha dato anch’esso un esito incerto. Le richieste successive e il risultato già pubblicato hanno funzionato. I job accettati in attesa hanno completato il lavoro dopo il riavvio. [Compose](final/containers.log) ha mantenuto il CSV e i permessi di accesso anche ricreando il container.
* [Retention](final/lifecycle.log). Quattro cicli da 20 import, download e controlli sui byte con retention_seconds impostato a 4. Dopo rimozione dell’originale locale e attesa di circa sei secondi, l’ultima attività di ciascun ciclo è risultata indisponibile. Il file queue.db è rimasto a 4.194.304 byte logici, da 2.486.272 a 2.502.656 byte allocati. Riutilizzo compatibile con le osservazioni, nessuna prova di rilascio totale dei byte al filesystem. [Carico di durata](durata.md), porta 9583.

Lo storico privato elenca le ultime 100 elaborazioni. Non c’è un editor di righe. La rimozione locale non elimina risultati ancora in retention. L’export comprende aggregati giornalieri e il grafico storico resta sui dati pubblici. Non sono stati verificati workbook complessi, correttezza contabile su valute eterogenee, carichi multi-host o ripristino da backup.
