<?php
require __DIR__.'/../app/services/php/store.php';
$db=store();
$db->exec('CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,category TEXT,price INTEGER,stock INTEGER CHECK(stock>=0));
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,buyer INTEGER);
CREATE TABLE IF NOT EXISTS lines(sale INTEGER,product INTEGER,qty INTEGER,cents INTEGER)');
if (!$db->query('SELECT count(*) FROM products')->fetchColumn()) {
    $insert=$db->prepare('INSERT INTO products(name,category,price,stock) VALUES(?,?,?,30)');
    foreach ([['Trail pack','Hiking',8500],['Flask','Hiking',1450],['Camp mug','Camp',995],
        ['Linen tent','Camp',24000],['Headlamp','Camp',3150],['Map case','Hiking',1250]] as $p)
        $insert->execute($p);
}
if (!$db->query('SELECT count(*) FROM orders')->fetchColumn()) {
    checkout($db,1,[1=>1,2=>2]);
    checkout($db,2,[1=>1,6=>1]);
    checkout($db,3,[2=>1,3=>3,6=>1]);
}
