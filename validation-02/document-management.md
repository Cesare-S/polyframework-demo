# Papertrail · seconda validazione

**Esito**. Il ciclo privato da upload a testo OCR scaricabile è utilizzabile sui dati di prova. Rimangono costi importanti per scansioni conservate, timeout e isolamento dei parser.

## Evoluzione

Nel [primo giro](../reports/document-management.md) si importava e indicizzava localmente. PHP serviva ricerca e tag, Python estraeva testo anche da scansioni. In 0.2.0 la [suite invariata](compat/check.log) conferma le pagine e il vecchio percorso CLI. Il [rifiuto MIME](final/mime.log) ha exit 2 con messaggio breve. Docker 0.1.0 ha avuto un timeout di registrazione del worker in questa ripetizione. La 0.2.0 ha superato la stessa prova.

L’[app aggiornata](document-management/README.md) mantiene separata la libreria pubblica di esempio. La nuova area privata usa autorizzazione PHP, multipart, archivio degli originali e indice delle attività in SQLite. L’SDK trasporta una risorsa reale. Python confronta SHA-256, apre i byte con PyMuPDF 1.26.7 ed esegue OCR inglese quando manca testo. Restituisce numero pagine, parole chiave, classe e un download testuale. I percorsi di input non dipendono dal nome del client. Reprocessing e cancellazione sono disponibili nell’[interfaccia](final/private-browser.log) e nelle [API](API.md).

## Evidenze

* [Prova funzionale](final/functional.log). Una richiesta con PDF nativo, scansione PDF e PNG, poi 18 invii con otto client. Input da 789 fino a 1.558.709 byte, con copie PDF di dimensioni crescenti. Le tre fixture iniziali producono «Invoice 2026 Total EUR 450», 26 byte e SHA-256 ce1397b2405a166f45b87ddc5340c47e79d2cbae82aa673414700d2c7a68070f. Verificati input e download per ogni job e accesso negato a un secondo utente.
* [Limiti](final/limits.log). Rifiutati file vuoto, firma non coerente, estensione non valida anche nel batch, nove file, 5.000.001 e 20.000.000 byte e nomi con separatori. Il 422 sulla richiesta da 20 MB viene dall’app, quindi il limite di 5 MB non protegge da ogni costo di ricezione. Il preflight cross-origin ha dato 405 senza autorizzazione CORS. Le operazioni private rifiutano sessione assente, token falso e origine estranea.
* Un PDF con intestazione plausibile e corpo corrotto ha ricevuto 202, poi failed al tentativo 2, errore handler e download 409. Distinguere accettazione da validità semantica. [Archivio](final/archive.log) conferma riscaricamento dell’originale, verifica bidirezionale, rigenerazione con nuovo ID, rimozione della copia locale e persistenza del risultato.
* [Processore dedicato](final/processor.log). Un secondo proprietario è respinto. Un job differito cancellato prima dell’avvio rimane cancelled con zero tentativi. Un altro differito di cinque secondi è terminato con poly jobs prima del riavvio del server web.
* [Guasto](final/recovery.log). Interrotti i quattro worker Python durante OCR. Quattro 503 sulle richieste in corso. Nei controlli successivi la home PHP resta 200 anche con anteprima 503. Dopo le attese cumulative di 50 ms, 500 ms e 2 s l’ultima anteprima torna 200. La verifica operativa deve comprendere entrambe le lingue.
* [Compose](final/containers.log) ha mantenuto l’output dopo riavvio e ricreazione. [Durata](durata.md), porta 9582, include OCR ripetuto e rimozione della copia applicativa dopo l’audit. Il core conserva ancora le proprie risorse secondo retention.

Nessun servizio OCR esterno. Il corpus è sintetico e limitato. Non è provata la qualità su scansioni degradate, PDF ostili, altre lingue o grandi archivi. Classe binaria Finance/General, ricerca testuale e modifica tag dei nuovi documenti privati non equivalgono alle funzioni di un archivio completo. Gli originali privati non entrano nell’indice pubblico. Non c’è una cancellazione coordinata di tutte le copie e dei backup.

## Controllo della memoria dopo la scadenza

La [controprova](final/memory.log) ha elaborato 90 volte la scansione, verificato audit e testo e cancellato ogni copia applicativa. Con retention di quattro secondi, dopo dieci secondi di inattività il primo e ultimo ID hanno restituito 410, con 23,9 MiB allocati per queue.db. Con impostazione predefinita (indicata da 0 nel log, campo omesso nel manifest) entrambi hanno restituito 200 e l’allocazione era di 134,2 MiB. In entrambe le configurazioni la RSS aggregata dei worker Python è salita da circa 203 a 555 MiB. Il minor spazio della coda non ha ridotto in proporzione la memoria dei worker. Non è possibile attribuire questo andamento a una perdita nel framework sulla base della sola RSS.
