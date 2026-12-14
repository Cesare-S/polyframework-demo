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
        $lines=basket($db,$items);
        $db->prepare('INSERT INTO orders(buyer) VALUES(?)')->execute([$buyer]);
        $order=(int)$db->lastInsertId();
        foreach ($lines as $l) {
            $update=$db->prepare('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?');
            $update->execute([$l['qty'],$l['id'],$l['qty']]);
            if (!$update->rowCount()) throw new RuntimeException('Stock changed');
            $db->prepare('INSERT INTO lines VALUES(?,?,?,?)')->execute([$order,$l['id'],$l['qty'],$l['cents']]);
        }
        $db->commit();
        return $order;
    } catch (Throwable $e) {
        $db->rollBack();
        throw $e;
    }
}
