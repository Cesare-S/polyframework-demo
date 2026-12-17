# Metodo e riproduzione

Esecuzione Linux amd64 del 17 dicembre 2026. Si è lavorato sulle copie dei tre progetti del commit `96c5acdadac0713d034f2d7aff0e32a9b71517e2`. Lo stato iniziale comprendeva inoltre prompt-agent.txt e reports.zip non tracciati, i seed SQLite e le virtualenv locali. I requisiti sono ricostruiti da prompt, README, test e [report iniziali](../reports/final-assessment.md). Nel checkout non è presente una specifica storica separata. Il vecchio [registro](../reports/framework-issues.md) resta la fonte per PF-001…008. I file originali restano al loro posto.

## Origine e ordine delle prove

1. CLI sul PATH e binari nelle tre .poly con medesimo SHA-256 della 0.1.0, SDK inclusi rilevati da doctor. Salvataggio di ambiente e test in [baseline](baseline/env.log). Eseguiti i test prima di modificare le funzionalità.
2. Ricerca della release con `curl -fsSL https://api.github.com/repos/Cesare-S/PolyFramework-Releases/releases/latest`. [Metadati e digest](compat/release.json), [note ufficiali](https://github.com/Cesare-S/PolyFramework-Releases/releases/tag/v0.2.0). L’installer ufficiale con POLY_VERSION=0.2.0 è stato eseguito in HOME temporanea con .local/bin in testa al PATH. Successiva controprova senza pin su copia della CLI 0.1.0 in [upgrade.log](compat/upgrade.log). Non è stata sostituita la CLI preesistente del workspace.
3. `poly create starter` in directory temporanea solo per confrontare gli artefatti di distribuzione. Copia dei binari ufficiali Linux e notice, aggiornamento della versione, del digest e di .dockerignore in ciascun progetto. Conservati tutti gli interpreti richiesti dai Dockerfile misti già personalizzati. Il build arg POLY_PYTHON dello starter è superfluo con il loro apt esplicito. Nomi Compose isolati già nella prova baseline. Nuovo giro con codice, route, manifest e dati invariati in [compat](compat/env.log). Conferma del core realmente avviato dai banner nei log, SDK legati al binario, nessuna versione semantica autonoma accertata.
4. Solo dopo la compatibilità, abilitate le nuove API, copie del manuale generato e guida locale, pool, storage dei job e nuove tabelle create al primo utilizzo. Volume jobs separato con proprietario impostato dagli argomenti di build. Nessuna conversione degli ordini o degli archivi pubblici. I vecchi GET restano disponibili. Il catalogo è condiviso, le statistiche pubbliche sono limitate ai buyer sintetici. Le nuove funzioni usano token opachi con hash e scadenza, controlli per proprietario e dati locali. I progetti rimangono autonomi.
5. Le firme pubbliche sono state verificate con Reflection PHP e inspect Python sullo starter, senza lettura del sorgente del framework o modifiche agli SDK. Le prove usano soltanto chiamate pubbliche. Osservazioni tramite stdout/stderr, processi figli, filesystem e SQL sui soli DB applicativi. Nessuna lettura interna del contenuto di queue.db.

## Preparazione

Dalla radice del repository, usare una directory di test e porte libere. Il binario installato nella sessione è in `/tmp/pf02/.local/bin`. Per una nuova macchina eseguire in una shell dedicata, cambiando la versione per la baseline.

~~~bash
prefix=$(mktemp -d)
mkdir -p "$prefix/.local/bin"
export PATH="$prefix/.local/bin:$PATH"
curl -fsSL https://raw.githubusercontent.com/Cesare-S/PolyFramework-Releases/main/install.sh -o "$prefix/install.sh"
HOME="$prefix" POLY_VERSION=0.2.0 sh "$prefix/install.sh"
poly --version
cd validation-02
(cd ecommerce && php config/seed.php)
(cd document-management && sh config/setup.sh && sh config/seed.sh)
(cd business-intelligence && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python config/seed.py)
python3 -m venv "$prefix/tests"
"$prefix/tests/bin/pip" install -r requirements-test.txt
export PATH="$prefix/tests/bin:$PATH"
bash replay.sh
~~~

Lo script [replay.sh](replay.sh) usa copie in una directory temporanea e installa Chromium in un percorso separato. Richiede Docker/Compose, PHP CLI con PDO SQLite e fileinfo, Python con venv, Node, npm, curl e sha256sum. I test originali usano le porte 8081–83 e 8097–98. Quelli aggiuntivi usano porte loopback tra 8181 e 9783. Eseguire i seed solo su copie pulite. Per il server di ciascun progetto, seguire il suo README e usare `poly dev` dalla radice del progetto. Ogni app usa il proprio PATH e la propria directory storage. Non copiare database dei job mentre sono aperti.

Per ripetere la fase storica estrarre il commit originale in directory temporanea con `git archive 96c5acdadac0713d034f2d7aff0e32a9b71517e2 | tar -x -C "$dest"`, copiare original.sh, preparare i seed e le dipendenze del browser come in replay.sh. Usare un nome univoco a livello radice nei compose.yaml per evitare interferenze con altri progetti. Per ciascuna release installata, popolare .poly dal relativo starter o usare il download del Dockerfile, quindi dalla copia storica eseguire `mkdir baseline`, `bash original.sh baseline` e `bash reports/docker.sh`. Prima di ripetere con destinazione compat aggiornare soltanto la distribuzione come al punto 3. Gli script storici riscrivono raw.json e i log Docker nella propria copia. Nei primi due giri il log Chromium si chiama browser.log. Nella ripetizione si chiama legacy-browser.log per distinguerlo dalla nuova UI.

## Prove permanenti ed evidenze

I log sono sotto [final](final/). Ogni modulo in [tests](tests/) si esegue con `python3 -u tests/NOME.py` dalla directory di validazione. [run.sh](tests/run.sh) registra anche durata shell ed esito. Usare copie per non sovrascrivere evidenze. I test isolati preparano dati sintetici con copie temporanee, segreti casuali e variabili di configurazione locali. Gli arresti riguardano solo processi creati da questi test. Il test container rimuove soltanto i volumi del progetto temporaneo casuale a prova finita.

|Scenario e attesa|Script e risultati|
|---|---|
|Regressione, CLI, input e viste originali, Chromium|[original.sh](original.sh), [check](final/check.log), [browser](final/legacy-browser.log), [probe](final/probe.log), [contesa](final/contention.log), [nuova UI](final/private-browser.log)|
|HTTP completo, middleware, callback, timeout, risorsa binaria con NUL e byte FF|[contract](tests/contract.py), [esiti](final/contract.log)|
|Ordini e scorte, OCR, filtri, valori indipendenti, ACL, errori|[functional](tests/functional.py), [esiti con LARGE=1](final/functional.log), [prima prova con quattro worker](final/initial/functional.log)|
|Copia originale, digest, rigenerazione e rimozione|[archive](tests/archive.py), [esiti](final/archive.log)|
|Limiti file, accessi e percorsi|[limits](tests/limits.py), [esiti](final/limits.log)|
|Timeout su lock, arresto dopo dispatch|[uncertain](tests/uncertain.py), [prima](final/before-lock/uncertain.log), [dopo](final/uncertain.log)|
|Crash, kill e stop, tentativi e risultati persistiti|[recovery](tests/recovery.py), [esiti](final/recovery.log), [processore dedicato](final/processor.log), [container](final/containers.log)|
|Carico e pool, contesa su job e HTTP|[saturation](tests/saturation.py), [campioni](final/saturation.jsonl), [fairness](final/fairness.log), [benchmark](benchmark.md)|
|Retention breve e spazio allocato|[lifecycle](tests/lifecycle.py), [risultati](final/lifecycle.log)|
|Aggregazione ripetuta 30/60/300 s, richieste contemporanee e cancellazioni|[long](tests/long.py), [risultati](final/long.log)|
|Durata di almeno 1800 s per app|[soak](tests/soak.py), [misure](durata.md), serie definitive 9581–83 con BASE_PORT=9581 AUDIT=1|

[summary.py](tests/summary.py) rigenera il benchmark senza argomenti e le tabelle di durata con `soak` sui campioni conservati. I file .server sono compressi a fine prova. Per le misure di durata la latenza HTTP include il client. La CPU aggrega i tempi dei processi vivi, quindi può sottostimare i processi terminati. I giri si sono in parte sovrapposti su due CPU. Le differenze temporali sul codice finale non isolano l’effetto della release. Il confronto più diretto è baseline contro compat. I tempi indicati dai log sono osservazioni locali e dipendono anche da cache, startup e carico del runner.

## Precisazioni sui giri diagnostici

* Lo snapshot iniziale con conferma persa è riproducibile sostituendo, nella sola copia temporanea, ecommerce/app/controllers/php/api.php con [la versione precedente](final/before-lock/api.php.txt) ed eseguendo tests/uncertain.py. Il primo assert sulla cardinalità dei job deve rendere visibile il problema. Il secondo scenario sul codice aggiornato usa un arresto controllato nella copia creata dal test.
* [Timeout](tests/timeout.py) in una copia con un worker Python. [Configurazione](tests/settings.py) verifica tramite validate i nomi candidati senza intervenire nel motore. [Memoria](tests/memory.py) confronta scansioni con retention breve e predefinita. I risultati con esito negativo si trovano anche sotto final/initial, final/pre-archive e final/before-lock. Il primo test esplorativo tests/smoke.py veniva eseguito con reports/servers.py prima del passaggio alle copie temporanee.
* Per la build da rete si è copiato il progetto shop in una directory temporanea con .poly contenente solo LICENSE e i tre notice .txt. Eseguito `docker build --progress=plain .`. Per la prova Compose, tests/containers.py usa una copia per app, un nome progetto casuale e ripete gli assert sui byte dopo restart e up -d --force-recreate. Docker 0.1 e compat usano lo script originale.
* Per la sola serie definitiva eseguire `BASE_PORT=9581 AUDIT=1 python3 -u tests/soak.py`. I log vuoti mixed.log, audited.log ed endurance.log sono gli stdout/stderr dei runner nelle prove senza eccezioni globali. Le misure e gli errori per ciclo sono nei JSONL. Per durata, il marcatore iniziale è epoch UTC e t e duration sono secondi monotoni. Non misurati separatamente i tempi di ogni singolo assert o di tutte le operazioni manuali.
