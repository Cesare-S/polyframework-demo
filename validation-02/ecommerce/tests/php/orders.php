<?php
require 'app/services/php/store.php';
$db=new PDO('sqlite::memory:');
$db->exec("CREATE TABLE products(id INTEGER,name,stock INTEGER,price INTEGER);
INSERT INTO products VALUES('1','Test',2,123);
CREATE TABLE orders(id INTEGER PRIMARY KEY,buyer);
CREATE TABLE lines(sale,product,qty,cents)");
checkout($db,1,[1=>1]);
try {
    checkout($db,2,[1=>2]);
    throw new Exception('Oversold');
} catch (InvalidArgumentException $expected) {}
if ($db->query('SELECT sum(cents) FROM lines')->fetchColumn()!=123 ||
    $db->query('SELECT stock FROM products')->fetchColumn()!=1 || $db->inTransaction())
    throw new Exception('Bad transaction');
echo "PASS checkout and rollback\n";
