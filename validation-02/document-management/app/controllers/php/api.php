<?php
use PolyFramework\{Response,Worker,Job};

function dbApi(): PDO {
    $db=new PDO('sqlite:storage/private.db');
    $db->exec('PRAGMA busy_timeout=3000;
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT UNIQUE,password TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,owner INTEGER,expires INTEGER);
        CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY,contents BLOB,options TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,owner INTEGER,label TEXT,digest TEXT)');
    return $db;
}
function sqlApi($db,$sql,...$args) {
    $s=$db->prepare($sql);
    $s->execute($args);
    return $s;
}
function identity($r) {
    return (int)sqlApi(dbApi(),'SELECT owner FROM sessions WHERE token=? AND expires>?',
        hash('sha256',$r->headers->get('Authorization','')),time())->fetchColumn();
}
function guardApi($r) {
    if ($r->phase==='before') {
        if ($r->headers->has('Origin') && $r->headers->get('Origin')!=='http://'.$r->host)
            return Response::text('Origin denied',403);
        if (!identity($r)) return Response::text('Sign in',401);
    }
    return null;
}
function payload($r) {
    try { $a=(array)$r->json(); } catch(Throwable) { throw new InvalidArgumentException(); }
    return $a;
}
function accountApi($r) {
    $a=payload($r);
    $name=$a['name']??'';
    $pass=$a['password']??'';
    if (!is_string($name)||!preg_match('/^[a-z0-9_-]{3,32}$/D',$name)||!is_string($pass)||
        strlen($pass)<12||strlen($pass)>72||str_contains($pass,"\0")) throw new InvalidArgumentException();
    $db=dbApi();
    if ($r->params['op']==='register') {
        if (!sqlApi($db,'INSERT OR IGNORE INTO users(name,password) VALUES(?,?)',$name,password_hash($pass,PASSWORD_DEFAULT))->rowCount())
            return Response::text('Unavailable',409);
        $owner=(int)$db->lastInsertId();
    } else {
        $user=sqlApi($db,'SELECT * FROM users WHERE name=?',$name)->fetch();
        if (!$user||!password_verify($pass,$user['password'])) return Response::text('Denied',401);
        $owner=$user['id'];
    }
    $token='Bearer '.bin2hex(random_bytes(32));
    sqlApi($db,'DELETE FROM sessions WHERE expires<=?',time());
    sqlApi($db,'INSERT INTO sessions VALUES(?,?,?)',hash('sha256',$token),$owner,time()+7200);
    return Response::json(['authorization'=>$token]);
}
function submitApi($uid,$label,$args,$digest,$registry=null) {
    $contents=stream_get_contents($args['file']->open());
    if (hash('sha256',$contents)!==$digest) throw new InvalidArgumentException();
    $db=$registry??dbApi();
    if (!$registry) $db->exec('BEGIN IMMEDIATE');
    try {
        $id=Job::dispatch('insights.process',$args,['attempts'=>2,'timeout_ms'=>420000]);
        sqlApi($db,'INSERT INTO tasks VALUES(?,?,?,?)',$id,$uid,$label,$digest);
        unset($args['file']);
        saveSource($db,$id,$contents,$args);
        if (!$registry) $db->exec('COMMIT');
        return compact('id','label','digest');
    } catch (Throwable $e) {
        if (!$registry) $db->exec('ROLLBACK');
        throw $e;
    }
}
function api($r) {
    try {
        $op=$r->params['op'];
        if (str_starts_with($r->path,'/account/')) {
            if (!in_array($op,['login','register'],true)) return Response::text('Missing',404);
            return accountApi($r);
        }
        $uid=identity($r);
        if (!$uid) return Response::text('Sign in',401);
        $db=dbApi();
        if ($op==='logout' && $r->method==='POST') {
            sqlApi($db,'DELETE FROM sessions WHERE token=?',hash('sha256',$r->headers->get('Authorization')));
            return Response::text('Signed out');
        }
        if (in_array($op,['audit','original','retry','forget'],true)) return sourceApi($r,$uid,$op);
        if ($op==='list') return Response::json(sqlApi($db,'SELECT * FROM tasks WHERE owner=? ORDER BY rowid DESC LIMIT 100',$uid)->fetchAll(PDO::FETCH_ASSOC));
        if ($op==='ping') return Response::json(Worker::call('insights.verify',['user'=>$uid]));
        if (in_array($op,['status','result','download','cancel'],true)) {
            $id=$r->query->get('id','');
            if (!sqlApi($db,'SELECT 1 FROM tasks WHERE owner=? AND id=?',$uid,$id)->fetchColumn())
                return Response::text('Missing',404);
            if ($op==='cancel' && $r->method==='POST') Job::cancel($id);
            try {
                $state=(array)Job::status($id);
            } catch (\PolyFramework\RpcError $e) {
                if ($e->getCode()==-32601) return Response::text('Job no longer available',410);
                throw $e;
            }
            if ($op==='status'||$op==='cancel') return Response::json($state);
            if ($state['state']!=='succeeded') return Response::json($state,409);
            $value=(array)Job::result($id);
            if ($op==='download') return Response::download(stream_get_contents($value['file']->open()),$value['name'],$value['mime']);
            unset($value['file']);
            return Response::json($value);
        }
        return domainApi($r,$uid,$op);
    } catch (InvalidArgumentException|TypeError $e) {
        return Response::text('Invalid input',422);
    } catch (Throwable $e) {
        error_log(get_class($e).' '.$e->getCode().' line '.$e->getLine());
        return Response::text('Check history before retry',503);
    }
}
function domainApi($r,$uid,$op) {
    if ($op!=='upload'||$r->method!=='POST'||!$r->files||count($r->files)>8) throw new InvalidArgumentException();
    $batch=[];
    foreach ($r->files as $file) {
        $ext=strtolower(pathinfo($file->name,PATHINFO_EXTENSION));
        if (!in_array($ext,FORMATS,true)||$file->size<1||$file->size>MAX_BYTES||
            strpbrk($file->name,"/\\")!==false) throw new InvalidArgumentException();
        $stream=$file->open();
        $prefix=fread($stream,8);
        if (($ext==='pdf' && !str_starts_with($prefix,'%PDF-')) ||
            ($ext==='png' && $prefix!=="\x89PNG\r\n\x1a\n")) throw new InvalidArgumentException();
        rewind($stream);
        $hash=hash_init('sha256');
        hash_update_stream($hash,$stream);
        fclose($stream);
        $digest=hash_final($hash);
        $seconds=filter_var($r->query->get('seconds','0'),FILTER_VALIDATE_INT);
        if (!in_array($seconds,[0,30,60,300],true) || ($seconds && !is_file('storage/validation.flag'))) throw new InvalidArgumentException();
        $batch[]=[$uid,$file->name,['file'=>$file->resource(),'ext'=>$ext,'digest'=>$digest,
            'category'=>$r->query->get('category','all'),'seconds'=>$seconds],$digest];
    }
    $out=[];
    foreach ($batch as $item) $out[]=submitApi(...$item);
    return Response::json($out,202);
}
const FORMATS=['pdf','png']; const MAX_BYTES=5000000;
function saveSource($db,$id,$contents,$options) {
    $q=$db->prepare('INSERT INTO sources VALUES(?,?,?)');
    $q->bindValue(1,$id);
    $q->bindValue(2,$contents,PDO::PARAM_LOB);
    $q->bindValue(3,json_encode($options,JSON_THROW_ON_ERROR));
    $q->execute();
}

// Called through Python after it has independently read the binary resource.
function confirmSource($args) {
    $a=(array)$args;
    return sqlApi(dbApi(),'SELECT label FROM tasks WHERE owner=? AND id=? AND digest=?',
        $a['user'],$a['id'],$a['digest'])->fetchColumn() ?: '';
}

function sourceApi($r,$uid,$op) {
    $db=dbApi();
    $id=$r->query->get('id','');
    $row=sqlApi($db,'SELECT * FROM sources JOIN tasks USING(id) WHERE owner=? AND id=?',$uid,$id)->fetch(PDO::FETCH_ASSOC);
    if (!$row) return Response::text('Missing',404);
    $options=json_decode($row['options'],true);
    $bytes=$row['contents'];
    if ($op==='original') return Response::download($bytes,'source.'.$options['ext']);
    if ($op==='audit') {
        $file=\PolyFramework\Resource::create($bytes);
        $result=Worker::call('insights.audit',['user'=>$uid,'id'=>$id,'file'=>$file]);
        return Response::json($result);
    }
    if ($r->method!=='POST') throw new InvalidArgumentException();
    if ($op==='forget') {
        sqlApi($db,'DELETE FROM sources WHERE id=?',$id);
        return Response::text('Local copy removed');
    }
    // Only reprocess immutable inputs. This operation never repeats checkout.
    $options['file']=\PolyFramework\Resource::create($bytes);
    return Response::json(submitApi($uid,$row['label'],$options,$row['digest']),202);
}
