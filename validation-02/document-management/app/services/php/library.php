<?php
function library(): PDO {
    $db=new PDO('sqlite:'.__DIR__.'/../../../storage/library.db');
    $db->exec('CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY, name TEXT UNIQUE,
        file TEXT, tags TEXT, status TEXT, content TEXT, category TEXT, keywords TEXT, pages INTEGER)');
    return $db;
}

function registerFile(PDO $db,string $path,string $tags): void {
    $ext=['application/pdf'=>'pdf','image/png'=>'png','image/jpeg'=>'jpg'];
    if (!is_file($path) || filesize($path)>5000000 || !isset($ext[$mime=mime_content_type($path)]))
        throw new InvalidArgumentException('Unsupported file or size');
    $file=hash_file('sha256',$path).'.'.$ext[$mime];
    $dest=__DIR__.'/../../../storage/'.$file;
    if (!file_exists($dest) && !copy($path,$dest)) throw new RuntimeException('Copy failed');
    $db->prepare("INSERT INTO docs(name,file,tags,status) VALUES(?,?,?,'pending')
        ON CONFLICT(name) DO UPDATE SET file=excluded.file,tags=excluded.tags,status='pending',
        content=NULL,category=NULL,keywords=NULL,pages=NULL")->execute([basename($path),$file,$tags]);
}
