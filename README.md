# PolyFramework 0.1.0 sul campo

Validazione indipendente del server di sviluppo su tre progetti generati separatamente con `poly create`. **Tre demo pubbliche locali parziali. Usare solo dati sintetici.** Nessun account, pagamento, caricamento dal browser o chiamata diretta PHP ↔ Python. Le due lingue hanno route autonome e leggono i dati applicativi del rispettivo progetto. Il browser riceve viste HTML.

|Progetto e istruzioni|Porta|Flusso verificato|Valutazione|
|---|---:|---|---|
|[Field Supply](ecommerce/README.md)|8081|Catalogo, preventivo, prodotti correlati e vendite|[Ecommerce](reports/ecommerce.md)|
|[Papertrail](document-management/README.md)|8082|Import locale, ricerca, OCR, anteprima e stati|[Documenti](reports/document-management.md)|
|[Metric Studio](business-intelligence/README.md)|8083|Import locale CSV/XLSX, KPI, filtri, grafico ed export|[BI](reports/business-intelligence.md)|

## Installazione e avvio

Ambiente provato Linux amd64, PHP CLI 8.4.27 con JSON, PDO SQLite e fileinfo, Python 3.14.2 con venv, curl e sha256sum. I database SQLite in storage sono indipendenti. Nessuna password necessaria. Nessun servizio AI. Docker e Compose opzionali. Da [distribuzione ufficiale](https://github.com/Cesare-S/PolyFramework-Releases) con [versione fissata](https://github.com/Cesare-S/PolyFramework-Releases/releases/tag/v0.1.0)

~~~sh
curl -fsSL https://raw.githubusercontent.com/Cesare-S/PolyFramework-Releases/main/install.sh | POLY_VERSION=0.1.0 sh
poly --version
(cd ecommerce && php config/seed.php)
(cd document-management && sh config/setup.sh && sh config/seed.sh)
(cd business-intelligence && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python config/seed.py)
~~~

Avviare in terminali distinti, dalla radice. Aprire http://127.0.0.1:8081/ oppure le porte 8082 e 8083. Arrestare con Ctrl+C prima dei test automatizzati.

~~~sh
(cd ecommerce && poly dev)
(cd document-management && . .venv/bin/activate && poly dev)
(cd business-intelligence && . .venv/bin/activate && poly dev)
~~~

Ogni README contiene le istruzioni indipendenti. STARTER.md conserva il manuale generato. Per i test usare i seed originali su checkout pulito. Servono Node per il controllo JS e porte locali 8081–8083, 8097–8098 libere. Dalla radice

~~~sh
python3 reports/servers.py bash reports/check.sh
python3 -u reports/probe.py
python3 reports/contention.py
python3 -u reports/bench.py
bash reports/docker.sh
~~~

La prova dei guasti avvia un progetto temporaneo e interrompe solo il proprio worker. I benchmark e lo script Docker riscrivono i rispettivi risultati. Per ripetere le interazioni su Chromium con Node 24

~~~sh
tools_dir=$(mktemp -d)
npm install --prefix "$tools_dir" playwright-core@1.66.0 @sparticuz/chromium@158.0.1
cp reports/browser.mjs "$tools_dir/"
python3 reports/servers.py node "$tools_dir/browser.mjs"
~~~

## Risultati

- [Matrice delle verifiche](reports/tests.md)
- [Problemi per priorità](reports/framework-issues.md)
- [Benchmark e dati grezzi](reports/benchmark.md)
- [Valutazione e roadmap](reports/final-assessment.md)
