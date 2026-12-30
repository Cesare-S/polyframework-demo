<?php
declare(strict_types=1);
use PolyFramework\{Worker,Job,Response,RpcError};
require getenv('POLY_SDK_ROOT').'/php/Worker.php';
require __DIR__.'/../../services/php/session.php';
require __DIR__.'/../../services/php/domain.php';
initDb();

function owned(string $owner,string $ref): ?array {
    return sql(db(),'SELECT * FROM operations WHERE owner=? AND ref=?',[$owner,$ref])->fetch(PDO::FETCH_ASSOC) ?: null;
}
function indexItems($r,array $s): Response {
    $rows=sql(db(),'SELECT ref,label,qty,job,created FROM operations WHERE owner=? ORDER BY created DESC,ref',[$s['owner']])->fetchAll(PDO::FETCH_ASSOC);
    return reply(['items'=>$rows,'stock'=>isCommerce()?(int)sql(db(),'SELECT remaining FROM inventory WHERE id=1')->fetchColumn():null]);
}
function submitItem($r,array $s): Response {
    $ref=$r->headers->get('X-Operation-Key','');
    if (!preg_match('/^[a-z0-9-]{8,64}$/D',$ref)) return problem('Invalid operation key',400);
    $input=prepareInput($r);
    if ($input instanceof Response) return $input;
    [$label,$digest,$qty,$args]=$input;
    $db=db(); $db->exec('BEGIN IMMEDIATE');
    try {
        $row=sql($db,'SELECT * FROM operations WHERE owner=? AND ref=?',[$s['owner'],$ref])->fetch(PDO::FETCH_ASSOC);
        if ($row && ($row['digest']!==$digest || $row['label']!==$label || (int)$row['qty']!==$qty)) {
            $db->exec('ROLLBACK'); return problem('Operation key conflict',409);
        }
        if (!$row) {
            if (isCommerce() && sql($db,'UPDATE inventory SET remaining=remaining-? WHERE id=1 AND remaining>=?',[$qty,$qty])->rowCount()!==1) {
                $db->exec('ROLLBACK'); return problem('Insufficient stock',409);
            }
            sql($db,'INSERT INTO operations VALUES(?,?,?,?,?,NULL,?)',[$s['owner'],$ref,$label,$digest,$qty,time()]);
        }
        $db->exec('COMMIT');
    } catch (Throwable $e) { $db->exec('ROLLBACK'); throw $e; }
    if ($row && $row['job']) return reply(['ref'=>$ref,'job'=>$row['job']],202);
    // Avoid blindly resubmitting an uncertain operation after key retention.
    if ($row && time()-(int)$row['created']>=3500) return problem('Manual reconciliation required',409);
    $key=hash('sha256',$s['owner'].':'.$ref);
    try { $id=Job::dispatch('compute.process',$args,['key'=>$key]); }
    catch (RpcError $e) { return problem('Job not confirmed; retry with the same operation key',503); }
    sql($db,'UPDATE operations SET job=? WHERE owner=? AND ref=?',[$id,$s['owner'],$ref]);
    return reply(['ref'=>$ref,'job'=>$id],202);
}
function inspectItem($r,array $s): Response {
    $row=owned($s['owner'],$r->params['ref']);
    if (!$row) return problem('Not found',404);
    if (!$row['job']) return reply(['state'=>'unconfirmed']);
    try {
        $state=Job::status($row['job']);
        if ($state->state==='succeeded') return reply(['state'=>'succeeded','data'=>Job::result($row['job'])->summary]);
        return reply(['state'=>$state->state]);
    } catch (RpcError $e) { return problem('Job unavailable',410); }
}
function downloadItem($r,array $s): Response {
    $row=owned($s['owner'],$r->params['ref']);
    if (!$row) return problem('Not found',404);
    if (!$row['job']) return problem('Job not confirmed',409);
    try {
        if (Job::status($row['job'])->state!=='succeeded') return problem('Not ready',409);
        return Response::download(Job::result($row['job'])->file->open(),resultName(),resultType())->header('Cache-Control','no-store');
    } catch (RpcError $e) { return problem('Result unavailable',410); }
}
Worker::serve([],http:[
    'api.login'=>'login','api.logout'=>protectedAction('logout',true),
    'api.session'=>protectedAction(fn($r,$s)=>reply($s)),
    'api.index'=>protectedAction('indexItems'),'api.submit'=>protectedAction('submitItem',true),
    'api.inspect'=>protectedAction('inspectItem'),'api.download'=>protectedAction('downloadItem'),
]);
