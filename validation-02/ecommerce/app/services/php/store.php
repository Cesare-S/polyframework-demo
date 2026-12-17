<?php
function store(): PDO {
    $db = new PDO('sqlite:'.__DIR__.'/../../../storage/shop.db');
    $db->exec('PRAGMA busy_timeout=3000');
    return $db;
}

function basket(PDO $db, array $items): array {
    if (!$items || count($items)>50) throw new InvalidArgumentException();
    $find=$db->prepare('SELECT * FROM products WHERE id=?');
    $lines=[];
    foreach ($items as $id=>$qty) {
        $find->execute([$id]);
        $p=$find->fetch(PDO::FETCH_ASSOC);
        if (!is_int($id) || !$p || !is_int($qty) || $qty<1 || $qty>$p['stock'])
            throw new InvalidArgumentException();
        $lines[]=['id'=>$id,'name'=>$p['name'],'qty'=>$qty,'cents'=>$qty*$p['price']];
    }
    return $lines;
}

function checkout(PDO $db, int $buyer, array $items): int {
    $db->beginTransaction();
    try {
        $order=placeOrder($db,$buyer,basket($db,$items));
        $db->commit();
        return $order;
    } catch (Throwable $e) {
        $db->rollBack();
        throw $e;
    }
}

function placeOrder($db,$buyer,$lines) {
    $db->prepare('INSERT INTO orders(buyer) VALUES(?)')->execute([$buyer]);
    $order=(int)$db->lastInsertId();
    foreach ($lines as $l) {
        $update=$db->prepare('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?');
        $update->execute([$l['qty'],$l['id'],$l['qty']]);
        if (!$update->rowCount()) throw new RuntimeException('Stock changed');
        $db->prepare('INSERT INTO lines VALUES(?,?,?,?)')->execute([$order,$l['id'],$l['qty'],$l['cents']]);
    }
    return $order;
}

function webOrder($db,$uid,$key,$items) {
    ksort($items);
    $input=json_encode($items,JSON_THROW_ON_ERROR);
    $db->exec('BEGIN IMMEDIATE');
    try {
        $old=sqlApi($db,'SELECT * FROM purchases WHERE owner=? AND ref=?',$uid,$key)->fetch(PDO::FETCH_ASSOC);
        if ($old) {
            if ($old['input']!==$input) throw new InvalidArgumentException();
            $db->exec('COMMIT');
            return $old;
        }
        $lines=basket($db,$items);
        $id=placeOrder($db,-$uid,$lines);
        $receipt=json_encode(compact('id','lines'),JSON_THROW_ON_ERROR);
        sqlApi($db,'INSERT INTO purchases(owner,ref,input,sale,receipt) VALUES(?,?,?,?,?)',$uid,$key,$input,$id,$receipt);
        sqlApi($db,'DELETE FROM carts WHERE owner=? AND items=?',$uid,$input);
        $db->exec('COMMIT');
        return ['sale'=>$id,'receipt'=>$receipt,'job'=>null];
    } catch (Throwable $e) {
        $db->exec('ROLLBACK');
        throw $e;
    }
}
