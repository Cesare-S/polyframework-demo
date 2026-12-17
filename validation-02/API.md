# Private workspace on PolyFramework 0.2.0

Run one project from its own root with the seeded data and the interpreter environment from its README. Use loopback and synthetic inputs. Each project has a separate account database. Existing public URLs still serve the demo. No payment is taken.

## Authentication

POST JSON to `/account/register` or `/account/login`. Use a lowercase name of 3–32 letters, digits, underscores or hyphens and a password of 12–72 bytes. Send the entire returned `authorization` value in the Authorization header for every private request. POST an empty JSON object to `/api/logout` to revoke the token. No cookie authenticates API requests. Use HTTP only on local loopback. Do not put credentials in the URL or in shell history.

## Job operations

All paths in this table start with `/api/`. Replace ID with the ID from the accepted response. Use an empty JSON object for POST commands without other arguments.

|Method|Path|Result|
|---|---|---|
|GET|list|Most recent 100 task references for this user|
|GET|status?id=ID|State, progress, attempt, timestamps and failure code|
|GET|original?id=ID|Application copy of the input|
|GET|audit?id=ID|Python computes SHA-256 over bytes passed by PHP and calls PHP back to verify ownership and digest. A matching input returns its label|
|GET|result?id=ID|Metadata and output digest for a successful job|
|GET|download?id=ID|Receipt, extracted text or daily CSV|
|POST|cancel?id=ID|Request cancellation and poll status again|
|POST|retry?id=ID|New processing job with the retained original, with no second checkout|
|POST|forget?id=ID|Delete only the application copy of the input for this job|
|GET|ping|Nested RPC round trip|

Check status after a 202. Progress may be stale even after completion. Inspect state first. A 404 hides a different owner's task. A 410 means that the owner's reference remains but the job lookup returned -32601. A 409 can indicate a pending or unsuccessful result. A job marked outcome_unknown requires reconciliation. Never use a retry to repeat an external side effect. Reprocessing creates a new task and source copy. Forgetting the local input does not delete the task, framework storage, order ledger, other copies or backups.

## Field Supply

* GET `catalog?q=map&category=Hiking&page=1` returns up to five products. Filters are optional.
* POST `cart` with `{"items":{"1":2,"2":1}}` to replace the saved cart. GET `cart` to load it. The browser saves selected quantities across searches and supports clearing the cart.
* POST `order` with `{"key":"example-0001","items":{"1":2,"2":1}}`. Use a new unique key per purchase. Reuse exactly the same payload and key after a timeout. The response includes the sale ID and receipt job ID. GET `orders` for the latest 100 purchases. The ledger contains an immutable receipt snapshot even if asynchronous processing is interrupted.
* On an unconfirmed receipt, inspect the task index and server logs. Retrying checkout with the same key may link a known task. A remaining 409 requires operator review. Do not create a new purchase to recover a missing receipt.
* Admin product creation requires an authenticated user and an X-Admin header matching a random secret in `storage/admin.key`. The endpoint is disabled when the file is absent. Generate a local secret with `(umask 077 && openssl rand -hex 32 > storage/admin.key)` only on initial setup. POST `product` with `{"name":"Lamp","category":"Camp","price":1500,"stock":10}`. To edit include integer id and previousStock. A stale stock count returns 409. Price is in cents.

## Papertrail and Metric Studio

POST multipart form data to `upload` with one to eight file parts named file. The result is a list of IDs, labels and input digests. A batch can be partially accepted if a later dispatch fails. Check the list before resubmitting. Uploads are separate from seeded public imports. Use short file names without directories.

* Papertrail accepts PDF or PNG up to 5,000,000 bytes per input, at most 12 pages and English OCR. View extracted text via download.
* Metric Studio accepts CSV or XLSX up to 10,000,000 bytes, 100,000 rows and an expanded XLSX limit of 64,000,000 bytes. Use date,category,amount as the exact column names. Optional query fields category, start and end filter the import. Use lowercase category codes and ISO calendar dates. Results include total cents, daily mean, population standard deviation and a forecast based on the last seven active days. CSV contains daily cents and an anomaly flag.
* The isolated BI tests create storage/validation.flag to enable repeat analysis for 30, 60 or 300 seconds. Leave this flag absent during normal use.
