# Carico misto su loopback
Un ciclo al secondo per app salvo ritardi. Quattro richieste concorrenti, un job ogni cinque cicli. La latenza e le RPS includono solo le quattro richieste.

|Porta|Durata s|HTTP|RPS|HTTP diversi da 200|p95 ms|Job riusciti|Download verificati e ciclo concluso|Cicli con eccezioni|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|8381|1800.89|7200|4.00|0|41.10|360|360|0|
|8382|1800.70|7176|3.99|0|41.15|359|359|0|
|8383|1800.85|7200|4.00|0|38.63|360|360|0|
|9181|1800.82|7200|4.00|0|36.16|360|360|0|
|9182|1800.01|7168|3.98|0|41.69|359|359|0|
|9183|1800.78|7200|4.00|0|36.05|360|360|0|
|9581|1800.79|7200|4.00|0|34.69|360|360|0|
|9582|1800.78|7176|3.98|0|38.33|359|359|0|
|9583|1800.77|7200|4.00|0|34.93|360|360|0|

## Risorse campionate
Core più figli attivi ogni 30 cicli, anche a inizio e fine. CPU in percentuale di un core, RSS sommata anche per pagine condivise, disco in blocchi allocati sotto storage. Esclusi client e log.

|Porta|CPU media %|RSS iniziale MiB|Picco osservato MiB|RSS finale MiB|Max processi|Max FD|Disco iniziale MiB|Disco finale MiB|Temp finali|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8381|1.48|186.1|199.3|120.5|9|64|0.09|1.15|0|
|8382|4.27|313.4|966.7|901.2|9|64|7.01|542.06|0|
|8383|1.50|189.7|203.4|123.2|9|64|0.08|3.36|0|
|9181|1.61|184.3|197.5|119.7|9|64|0.09|1.16|0|
|9182|4.79|313.0|1110.9|903.3|9|64|7.02|543.56|0|
|9183|1.63|190.5|204.1|125.2|9|64|0.09|3.36|0|
|9581|1.59|184.6|195.8|120.4|9|64|0.09|1.18|0|
|9582|4.65|313.0|1148.6|912.2|9|64|7.02|543.55|0|
|9583|1.60|190.1|202.9|125.4|9|64|0.09|3.36|0|

## Lettura dei dati

L’ultima cifra identifica e-commerce (1), documenti (2) e BI (3). La serie 8381–83 usa la prima correzione del download, 9181–83 aggiunge audit e rimozione dell’originale, **9581–83 è la serie definitiva** con registrazione protetta da lock. Le serie si sovrappongono in parte. Non sono repliche indipendenti a macchina scarica.

Il ciclo genera in parallelo home, due ping RPC e una vista Python. Ogni quinto ciclo lancia anche un ordine o import, poi interroga il job e confronta il digest del risultato col download. Nel giro definitivo sono inclusi anche audit della sorgente e rimozione della copia locale. I 21.576 HTTP della tabella finale sono solo le quattro sonde per ciclo, escludono le ulteriori richieste per job e amministrazione. Sono terminati 1.079 cicli con job verificato. Altri regimi di carico in [benchmark](benchmark.md).

* [Shop](final/9581.jsonl) e [log compresso](final/9581.log.gz)
* [Documenti](final/9582.jsonl) e [log compresso](final/9582.log.gz)
* [BI](final/9583.jsonl) e [log compresso](final/9583.log.gz)

La prova preliminare 8181–83 non è inclusa nelle tabelle dei giri riusciti. [Shop](final/soak.log) non è partito per un 403 sul prodotto di test. Il segreto passato nell’ambiente non è risultato utilizzabile e il progetto è passato a una chiave privata in storage. [Documenti](final/8182.jsonl) e [BI](final/8183.jsonl) hanno registrato 360 errori di download ciascuno, pur con job riusciti. La lettura esplicita dei byte della risorsa ha risolto il caso applicativo. Le evidenze negative restano nel risultato.
