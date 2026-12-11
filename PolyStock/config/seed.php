<?php
declare(strict_types=1);

use PolyStock\Db;

require dirname(__DIR__) . '/vendor/autoload.php';

$db = new Db();
$db->transaction(function () use ($db): void {
    $db->run('SELECT pg_advisory_xact_lock(181139205)');
    if ($db->one("SELECT id FROM products WHERE sku = 'DEMO-001'")) {
        echo "Demo data already present.\n";
        return;
    }

    $catalog = [
        'Beverages' => ['Sparkling Water', 'Earl Grey Tea', 'Colombian Coffee', 'Orange Juice', 'Ginger Ale', 'Oat Drink', 'Apple Cider', 'Jasmine Tea', 'Coconut Water', 'Lemonade'],
        'Household' => ['Dish Soap', 'Glass Cleaner', 'Laundry Powder', 'Paper Towels', 'Kitchen Sponges', 'Bin Liners', 'Surface Spray', 'Recycled Tissues', 'Dishwasher Tabs', 'Cleaning Cloths'],
        'Pantry' => ['Jasmine Rice', 'Red Lentils', 'Olive Oil', 'Rolled Oats', 'Chopped Tomatoes', 'Chickpeas', 'Spaghetti', 'Peanut Butter', 'Sea Salt', 'Wildflower Honey'],
        'Personal care' => ['Hand Wash', 'Mint Toothpaste', 'Oat Soap', 'Daily Shampoo', 'Cotton Pads', 'Lip Balm', 'Body Wash', 'Hand Cream', 'Dental Floss', 'Deodorant'],
        'Snacks' => ['Roasted Almonds', 'Dark Chocolate', 'Sea Salt Crisps', 'Trail Mix', 'Oat Biscuits', 'Rice Crackers', 'Dried Apricots', 'Popcorn', 'Sesame Bars', 'Pretzel Bites'],
    ];
    $suppliers = [];
    foreach (['Harbor Goods', 'North Mill', 'Maple Supply', 'Cedar Wholesale', 'Morning Trade', 'Farfield Foods', 'Stonebridge Trading', 'Clover Partners', 'West Pier Supply', 'Juniper Distribution'] as $index => $name) {
        $suppliers[] = $db->one('INSERT INTO suppliers(name,email) VALUES (?,?) RETURNING id', [$name, 'supplier' . ($index + 1) . '@example.test'])['id'];
    }

    $products = [];
    foreach ($catalog as $category => $names) {
        $categoryId = $db->one('SELECT id FROM categories WHERE name = ?', [$category])['id'];
        foreach ($names as $name) {
            $index = count($products) + 1;
            $cost = 92 + $index * 19;
            $initial = 90 + $index % 10;
            $product = $db->one(
                'INSERT INTO products(sku,name,description,category_id,cost_cents,price_cents,stock,threshold)
                 VALUES (?,?,?,?,?,?,?,?) RETURNING id,price_cents',
                [sprintf('DEMO-%03d', $index), $name, 'Sample catalog item for PolyStock.', $categoryId, $cost, $cost + 95 + $index * 7, $initial, 8 + $index % 7]
            );
            $products[] = $product;
            $db->run('INSERT INTO product_suppliers VALUES (?,?)', [$product['id'], $suppliers[($index - 1) % 10]]);
            $db->run(
                "INSERT INTO stock_movements(product_id,delta,note,occurred_at) VALUES (?,?,'Demo opening stock',current_date - interval '182 days')",
                [$product['id'], $initial]
            );
        }
    }
    for ($days = 181; $days >= 0; $days--) {
        if ($days % 7 === 0) {
            continue;
        }
        $sale = $db->one("INSERT INTO sales(sold_on,source) VALUES (current_date - CAST(? AS integer),'demo') RETURNING id", [$days]);
        for ($line = 0; $line < 3; $line++) {
            $product = $products[($days * 11 + $line * 17) % count($products)];
            $units = 1 + ($days + $line) % 4;
            $db->run('INSERT INTO sale_items VALUES (?,?,?,?)', [$sale['id'], $product['id'], $units, $product['price_cents']]);
            $db->run('UPDATE products SET stock=stock-? WHERE id=?', [$units, $product['id']]);
            $db->run(
                "INSERT INTO stock_movements(product_id,delta,note,sale_id,occurred_at) VALUES (?,?,'Demo sale',?,current_date - CAST(? AS integer))",
                [$product['id'], -$units, $sale['id'], $days]
            );
        }
    }
    foreach (array_slice($products, 0, 7) as $product) {
        $old = $db->one('SELECT stock FROM products WHERE id=?', [$product['id']])['stock'];
        $db->run('UPDATE products SET stock=3 WHERE id=?', [$product['id']]);
        $db->run("INSERT INTO stock_movements(product_id,delta,note) VALUES (?,?,'Demo stock adjustment')", [$product['id'], 3 - $old]);
    }
    echo "Seeded 50 products, 5 categories, 10 suppliers and six months of synthetic sales.\n";
});
