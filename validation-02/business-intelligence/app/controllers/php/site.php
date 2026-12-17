<?php
use PolyFramework\Worker;
require getenv('POLY_SDK_ROOT').'/php/Worker.php';
function dashboard(bool $history) {
    $db=new PDO('sqlite:'.__DIR__.'/../../../storage/metrics.db');
    $sql='SELECT id,name,created'.($history?',summary':'').' FROM sets ORDER BY id DESC LIMIT 50';
    $rows=$db->query($sql)->fetchAll(PDO::FETCH_ASSOC);
    foreach ($rows as &$row) {
        if ($history) $row['summary']=json_decode($row['summary'],true,512,JSON_THROW_ON_ERROR);
        else {
            $stmt=$db->prepare('SELECT DISTINCT category FROM entries WHERE dataset=? ORDER BY category');
            $stmt->execute([$row['id']]);
            $row['categories']=$stmt->fetchAll(PDO::FETCH_COLUMN);
        }
    }
    return Worker::view('page',['title'=>$history?'Analysis history':'Sales datasets',
        'note'=>'Last 50 imports · UTC · EUR','data'=>json_encode($rows,JSON_THROW_ON_ERROR)]);
}
require __DIR__.'/api.php';
Worker::serve(['site.datasets'=>fn($path)=>dashboard(false),'site.history'=>fn($path)=>dashboard(true)], functions:['site.source'=>'confirmSource','site.confirm'=>fn($args)=>'confirmed'],
    http:['site.api'=>'api'],middleware:['site.guard'=>'guardApi']);
