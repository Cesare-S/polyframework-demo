<?php
declare(strict_types=1);
use PolyFramework\{Worker,DB,Response};
require getenv('POLY_SDK_ROOT').'/php/Worker.php';
if (is_file('vendor/autoload.php')) require 'vendor/autoload.php';

function createItem($r): Response {
    $a=(array)$r->json();
    $ref=$a['ref']??null; $qty=$a['qty']??null;
    if (!is_string($ref)||!preg_match('/^[a-z0-9-]{1,64}$/D',$ref)||!is_int($qty)||$qty<1||$qty>10) return Response::json(['error'=>'Invalid input'],400);
    $db=DB::connection('main');
    $driver=getenv('APP_DRIVER');
    if ($driver==='mongodb') {
        try {
            $db->documents->insertOne(['ref'=>$ref,'qty'=>$qty,'title'=>'Invoice '.$ref]);
        } catch (\MongoDB\Driver\Exception\BulkWriteException $e) {
            if ($e->getCode()!==11000) throw $e;
        }
        $item=$db->documents->findOne(['ref'=>$ref]);
        if ((int)$item['qty']!==$qty) return Response::json(['error'=>'Conflict'],409);
    } elseif ($driver==='mysql') {
        $db->beginTransaction();
        try {
            // Serialize stock reservations; duplicate operation keys are checked
            // under the same row lock as the stock update.
            $stock=(int)$db->query('SELECT remaining FROM stock WHERE id=1 FOR UPDATE')->fetchColumn();
            $s=$db->prepare('SELECT qty FROM orders WHERE ref=?'); $s->execute([$ref]); $old=$s->fetchColumn(); $s->closeCursor();
            if ($old!==false && (int)$old!==$qty) { $db->rollBack(); return Response::json(['error'=>'Conflict'],409); }
            if ($old===false) {
                if ($stock<$qty) { $db->rollBack(); return Response::json(['error'=>'Insufficient stock'],409); }
                $db->prepare('INSERT INTO orders(ref,qty) VALUES(?,?)')->execute([$ref,$qty]);
                $db->prepare('UPDATE stock SET remaining=remaining-? WHERE id=1')->execute([$qty]);
            }
            $db->commit();
        } catch (Throwable $e) { if ($db->inTransaction()) $db->rollBack(); throw $e; }
    } else {
        $db->exec('BEGIN IMMEDIATE');
        try {
            $s=$db->prepare('SELECT qty FROM imports WHERE ref=?'); $s->execute([$ref]); $old=$s->fetchColumn(); $s->closeCursor();
            if ($old!==false && (int)$old!==$qty) { $db->exec('ROLLBACK'); return Response::json(['error'=>'Conflict'],409); }
            if ($old===false) $db->prepare('INSERT INTO imports(ref,qty) VALUES(?,?)')->execute([$ref,$qty]);
            $db->exec('COMMIT');
        } catch (Throwable $e) { $db->exec('ROLLBACK'); throw $e; }
    }
    // Release native connection and statement handles before nested RPC.
    unset($s,$db);
    return Response::json(Worker::call('analysis.item',['ref'=>$ref]));
}
function summary($r): Response { return Response::json(Worker::call('analysis.summary',[])); }
Worker::serve([],http:['api.create'=>'createItem','api.summary'=>'summary']);
