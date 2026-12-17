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
    $db=store();
    $db->exec('CREATE TABLE IF NOT EXISTS purchases(owner INTEGER, ref TEXT, input TEXT, sale INTEGER UNIQUE, receipt TEXT, job TEXT, PRIMARY KEY(owner,ref));
        CREATE TABLE IF NOT EXISTS carts(owner INTEGER PRIMARY KEY,items TEXT)');
    if ($op==='catalog') {
        $page=filter_var($r->query->get('page','1'),FILTER_VALIDATE_INT);
        if ($page<1||$page>10000) throw new InvalidArgumentException();
        $q=sqlApi($db,'SELECT * FROM products WHERE instr(lower(name),lower(?)) AND (?="" OR category=?) ORDER BY id LIMIT 5 OFFSET ?',
            $r->query->get('q',''),$r->query->get('category',''),$r->query->get('category',''),5*($page-1));
        return Response::json($q->fetchAll(PDO::FETCH_ASSOC));
    }
    if ($op==='orders') return Response::json(sqlApi($db,'SELECT ref,sale,receipt,job FROM purchases WHERE owner=? ORDER BY sale DESC LIMIT 100',$uid)->fetchAll(PDO::FETCH_ASSOC));
    if ($op==='cart' && $r->method==='GET')
        return Response::json(json_decode(sqlApi($db,'SELECT items FROM carts WHERE owner=?',$uid)->fetchColumn()?:'{}'));
    if ($r->method!=='POST') throw new InvalidArgumentException();
    $a=payload($r);
    if ($op==='product') {
        $name=is_file('storage/admin.key')?trim(file_get_contents('storage/admin.key')):'';
        if (!$name||!hash_equals($name,$r->headers->get('X-Admin',''))) return Response::text('Denied',403);
        foreach (['price','stock'] as $k) if (!is_int($a[$k]??null)||$a[$k]<0||$a[$k]>1000000) throw new InvalidArgumentException();
        foreach (['name','category'] as $k) if (!is_string($a[$k]??null)||!preg_match('/^[a-zA-Z0-9 -]{1,60}$/D',$a[$k])) throw new InvalidArgumentException();
        if (isset($a['id'])) {
            if (!is_int($a['id'])||!is_int($a['previousStock']??null)) throw new InvalidArgumentException();
            $changed=sqlApi($db,'UPDATE products SET name=?,category=?,price=?,stock=? WHERE id=? AND stock=?',
                $a['name'],$a['category'],$a['price'],$a['stock'],$a['id'],$a['previousStock']);
            return $changed->rowCount()?Response::json(['id'=>$a['id']]):Response::text('Stock changed',409);
        }
        sqlApi($db,'INSERT INTO products(name,category,price,stock) VALUES(?,?,?,?)',$a['name'],$a['category'],$a['price'],$a['stock']);
        return Response::json(['id'=>(int)$db->lastInsertId()],201);
    }
    $items=(array)($a['items']??[]);
    if ($op==='cart') {
        if ($items) basket($db,$items);
        ksort($items);
        sqlApi($db,'INSERT OR REPLACE INTO carts VALUES(?,?)',$uid,json_encode($items));
        return Response::json($items);
    }
    $key=$a['key']??'';
    if ($op!=='order'||!is_string($key)||!preg_match('/^[a-z0-9_-]{8,64}$/D',$key)) throw new InvalidArgumentException();
    $order=webOrder($db,$uid,$key,$items);
    $id=$order['sale'];
    $job=$order['job'];
    if (!$job || $job==='unconfirmed') {
        // Obtain the owner index lock before dispatch. Commit a separate durable
        // marker before crossing into the job queue, which cannot join SQLite.
        $registry=dbApi();
        $registry->exec('BEGIN IMMEDIATE');
        try {
            $job=sqlApi($db,'SELECT job FROM purchases WHERE sale=?',$id)->fetchColumn();
            $digest=hash('sha256',$order['receipt']);
            if ($job==='unconfirmed') {
                $known=sqlApi($registry,'SELECT id FROM tasks WHERE owner=? AND digest=? ORDER BY rowid LIMIT 1',$uid,$digest)->fetchColumn();
                if ($known) $job=$known;
            } elseif (!$job) {
                $file=\PolyFramework\Resource::create($order['receipt']);
                sqlApi($db,"UPDATE purchases SET job='unconfirmed' WHERE sale=?",$id);
                $job=submitApi($uid,"Order $id",['file'=>$file,'digest'=>$digest,'ext'=>'json'],$digest,$registry)['id'];
            }
            $registry->exec('COMMIT');
        } catch(Throwable $e) {
            $registry->exec('ROLLBACK');
            throw $e;
        }
        if ($job==='unconfirmed') return Response::json(compact('id','job'),409);
        sqlApi($db,'UPDATE purchases SET job=? WHERE sale=?',$job,$id);
    }
    return Response::json(compact('id','job'),202);
}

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
