<?php
use PolyFramework\Worker;
require getenv('POLY_SDK_ROOT').'/php/Worker.php';
require __DIR__.'/../../services/php/library.php';
require __DIR__.'/api.php';
Worker::serve(['site.library'=>function($path) {
    $term=$path['term']??'';
    $q=library()->prepare("SELECT id,name,tags,status,category,keywords,pages FROM docs
        WHERE instr(lower(name||' '||tags||' '||coalesce(content,'')||' '||coalesce(category,'')),lower(?))
        ORDER BY id DESC LIMIT 100");
    $q->execute([$term]);
    return Worker::view('page',['title'=>'Document library','note'=>'Latest 100 · Search names, tags, categories or full text',
        'data'=>json_encode($q->fetchAll(PDO::FETCH_ASSOC),JSON_THROW_ON_ERROR)]);
}], functions:['site.source'=>'confirmSource','site.confirm'=>fn($args)=>'confirmed'],
    http:['site.api'=>'api'],middleware:['site.guard'=>'guardApi']);
