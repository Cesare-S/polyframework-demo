<?php
declare(strict_types=1);
use PolyFramework\{Worker, Job, Resource, Response, RpcError};
require getenv('POLY_SDK_ROOT') . '/php/Worker.php';

function inspectJob($r) {
    $id = $r->params['id'];
    $state = Job::status($id);
    if ($state->state !== 'succeeded') return Response::json($state);
    $result = Job::result($id);
    return Response::json(['state'=>'succeeded','data'=>$result->summary]);
}
function downloadJob($r) {
    $result = Job::result($r->params['id']);
    return Response::download($result->file->open(), 'result.bin');
}
function info($r) {
    return Response::json(['app'=>getenv('APP_NAME'),'debug'=>getenv('APP_DEBUG')]);
}

function submit($r) {
    $a = (array)$r->json();
    $ref = $a['ref']; $qty = $a['qty'];
    if (!is_string($ref) || !preg_match('/^[a-z0-9-]{1,60}$/D',$ref) || !is_int($qty) || $qty < 1 || $qty > 10) return Response::text('Invalid order',400);
    $db = new PDO('sqlite:storage/orders.db');
    $db->exec('PRAGMA busy_timeout=1000');
    $db->exec('CREATE TABLE IF NOT EXISTS orders (ref TEXT PRIMARY KEY, qty INTEGER NOT NULL)');
    $db->exec('BEGIN IMMEDIATE');
    $s=$db->prepare('INSERT OR IGNORE INTO orders VALUES (?,?)'); $s->execute([$ref,$qty]);
    $s=$db->prepare('SELECT qty FROM orders WHERE ref=?'); $s->execute([$ref]);
    if ((int)$s->fetchColumn() !== $qty) { $db->exec('ROLLBACK'); return Response::text('Conflicting order',409); }
    $db->exec('COMMIT');
    $id=Job::dispatch('compute.process',['ref'=>$ref,'qty'=>$qty],['key'=>'order:'.$ref]);
    if ($r->headers->get('X-Audit-Crash')==='1') {
        // Test-only crash injection: retain the exact ID returned before exit.
        if (file_put_contents('storage/lost-ack.id', $id) !== strlen($id)) throw new RuntimeException('Audit marker failed');
        exit(81);
    }
    return Response::json(['id'=>$id],202);
}
Worker::serve([], http:['api.info'=>'info','api.submit'=>'submit','api.inspect'=>'inspectJob','api.download'=>'downloadJob']);
