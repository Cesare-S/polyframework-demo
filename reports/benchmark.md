# Benchmark esplorativo locale

Linux amd64, Intel Xeon Platinum 8370C, 2 CPU visibili, 7,8 GiB di RAM. CLI, motore e SDK 0.1.0, PHP 8.4.27 CLI con Xdebug caricato, Python 3.14.2, SQLite. Docker 29.9.2 e Compose 5.6.1 usati per prove funzionali separate. Dipendenze nei README delle singole app.

Dopo i tre seed, da root e con porte libere, eseguire

~~~sh
python3 -u reports/bench.py > reports/bench.log 2> reports/bench-stderr.log
python3 reports/contention.py
~~~

Lo script riscrive [raw.json](raw.json). Ogni campione HTTP riporta millisecondi, stato, byte letti (zero convenzionale per errori). Vedi [output](bench.log), [log runtime](bench-stderr.log) e [controllo minimo](contention.log). Tre creazioni in directory temporanee hanno richiesto 30,822, 24,060 e 28,762 ms. Tempi shell originali per i tre progetti in ordine 29, 24 e 25 ms. Configurazione e sviluppo non cronometrati.

|Progetto|Primo avvio del test in ms|Nuovo avvio in ms|
|---|---:|---:|
|Ecommerce|92,65|84,27|
|Documenti|280,14|213,78|
|BI|109,82|89,04|

Una osservazione per fase, dal lancio alla prima home letta con polling ogni 20 ms e attesa finale di 20 ms. Cache di sistema già usate, primo giro isolato, secondo con progetti avviati progressivamente e lasciati attivi. SIGTERM a riposo e codice 0 in tutti i casi.

## Richieste HTTP

Tutti e tre i server nativi attivi. Una richiesta di riscaldamento per gruppo, poi urllib su loopback con nuove connessioni e 1 o 4 thread senza pause. Latenze end-to-end in ms, quantili per rango superiore. Le statistiche includono gli errori. RPS indica tentativi al secondo. RSS finale somma motore e figli diretti, può contare pagine condivise più volte. CPU aggregata per intervallo dai tick di /proc, 100% equivale a un core. Intervalli brevi, granularità limitata, nessun picco RAM misurato.

|Porta e percorso|Client|N|p50|p95|p99|RPS|503|RSS MiB|CPU %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8081 /|1|100|0.989|2.345|2.735|860.6|0|50.9|51.6|
|8081 /|4|100|2.409|5.307|7.322|1354.7|66|52.8|40.6|
|8081 /sales|1|100|0.858|2.212|2.674|908.5|0|53.9|63.6|
|8081 /sales|4|100|1.977|4.341|5.437|1773.8|68|53.9|35.5|
|8081 /find/ + 8192 B|1|50|0.749|3.023|5.89|837.9|0|54.6|50.3|
|8081 /find/ + 8192 B|4|50|2.323|4.161|4.774|1552.6|22|55.0|31.1|
|8082 /preview/1|1|30|2.334|3.005|3.334|422.9|0|87.4|84.6|
|8082 /preview/1|4|30|2.033|5.573|5.97|1505.7|23|87.9|100.4|
|8082 /preview/3|1|10|85.287|102.573|102.573|11.4|0|138.9|98.8|
|8082 /preview/3|4|10|1.555|83.671|83.671|118.4|9|146.5|106.6|
|8083 /report/1|1|100|0.991|1.546|1.853|887.3|0|53.6|71.0|
|8083 /report/1|4|100|2.4|8.285|12.529|1168.2|68|54.0|46.7|

**Tasso di errore** 0/390 in serie e 256/390 (65,6%) con quattro client. La mediana di 1,555 ms per OCR concorrente include nove rifiuti su dieci. In serie la mediana dell'anteprima scansionata è 85,287 ms, contro 2,334 ms per PDF con testo. Con dieci campioni p95 e p99 coincidono col massimo. Il percorso da 8192 byte misura il rifiuto applicativo di una ricerca troppo lunga con pagina HTTP 200. La prova SDK separata ha accettato 8192 byte e restituito 431 a 65536 e 1048576 byte di percorso.

Con [contention.py](contention.py), sul saluto generato con pausa PHP di 300 ms, ognuno dei tre gruppi di quattro ha prodotto un 200 e tre 503. Richiesta successiva 200. Vedi PF-005. Non usare il throughput lordo per stimare capacità utile.

## Calcolo separato

Python puro, righe sintetiche già in memoria, 28 giorni, cinque iterazioni di normalizzazione e analisi con controllo del totale. Mediane di 0,403 ms per 100 righe, 33,548 ms per 10000 e 351,204 ms per 100000. Campioni in raw.json, esclusi parser, database e rendering. Il report HTTP BI usa 28 righe. I tempi non sono sottraibili per stimare overhead RPC. Chiamate dirette e trasferimento tipizzato tra linguaggi bloccati da PF-002. Nessuna baseline comparativa o deduzione sulle prestazioni in produzione.

## Docker

Eseguire bash reports/docker.sh dopo i seed. Build, avvio e arresto sequenziali con nomi Compose separati. Test HTTP passati su ogni container dopo correzione della riga apt e attesa attiva del listener. [Ecommerce](ecommerce-docker.log), [documenti](document-management-docker.log), [BI](business-intelligence-docker.log), [errori iniziali](initial-errors.log). I tempi di build dipendono da rete e cache e non sono stati cronometrati.
