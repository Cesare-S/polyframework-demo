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
    try {
        $key=$r->headers->get('X-Operation-Key');
        $id=Job::dispatch('compute.process',['file'=>$r->resource(),'mode'=>$r->headers->get('X-Audit-Mode') ?? 'csv'],['key'=>$key ?? '']);
        return Response::json(['id'=>$id],202);
    } catch (RpcError $e) {
        return Response::json(['code'=>$e->getCode()],409);
    }
}
Worker::serve([], http:['api.info'=>'info','api.submit'=>'submit','api.inspect'=>'inspectJob','api.download'=>'downloadJob']);
