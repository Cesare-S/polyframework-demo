<?php
declare(strict_types=1);

namespace PolyStock;

use DomainException;

final class Stock
{
    public function __construct(private Db $db) {}

    public function movement(array $data, int $userId): void
    {
        $productId = Input::integer($data['product_id'] ?? null, 'Product ID');
        $quantity = Input::integer($data['quantity'] ?? null, 'Quantity');
        $note = Input::text($data['note'] ?? null, 'movement note', 200);
        $delta = match ($data['direction'] ?? null) {
            'in' => $quantity,
            'out' => -$quantity,
            default => throw new DomainException('Choose a movement direction.'),
        };
        $this->db->transaction(function () use ($productId, $delta, $note, $userId): void {
            $this->adjust($productId, $delta, $note, $userId);
        });
    }

    private function adjust(int $productId, int $delta, string $note, int $userId, ?int $saleId = null): void
    {
        if (!$this->db->one(
            'UPDATE products SET stock=stock+? WHERE id=? AND active AND stock::bigint+? BETWEEN 0 AND 1000000000 RETURNING id',
            [$delta, $productId, $delta]
        )) {
            throw new DomainException('Product is inactive, unavailable, or has insufficient stock.');
        }
        $this->db->run(
            'INSERT INTO stock_movements(product_id,delta,note,user_id,sale_id) VALUES (?,?,?,?,?)',
            [$productId, $delta, $note, $userId, $saleId]
        );
    }

    public function sell(array $data, int $userId): int
    {
        $products = $data['product_id'] ?? null;
        $quantities = $data['quantity'] ?? null;
        if (!is_array($products) || !is_array($quantities) || array_keys($products) !== array_keys($quantities) || !$products || count($products) > 20) {
            throw new DomainException('Enter between one and twenty sale lines.');
        }
        $items = [];
        foreach ($products as $index => $product) {
            $id = Input::integer($product, 'Product ID');
            $quantity = Input::integer($quantities[$index], 'Quantity');
            $items[$id] = ($items[$id] ?? 0) + $quantity;
        }
        ksort($items, SORT_NUMERIC);
        return $this->db->transaction(function () use ($items, $userId): int {
            $saleId = $this->db->one("INSERT INTO sales(source,user_id) VALUES ('manual',?) RETURNING id", [$userId])['id'];
            foreach ($items as $id => $quantity) {
                $product = $this->db->one('SELECT price_cents FROM products WHERE id=? AND active FOR UPDATE', [$id]);
                if (!$product) {
                    throw new DomainException('A product in this sale is unavailable.');
                }
                $this->adjust($id, -$quantity, 'Sale #' . $saleId, $userId, $saleId);
                $this->db->run('INSERT INTO sale_items VALUES (?,?,?,?)', [$saleId, $id, $quantity, $product['price_cents']]);
            }
            return $saleId;
        });
    }

    public function inventory(array $query): array
    {
        [$from, $to] = Input::period($query);
        $product = Input::integer($query['product'] ?? '0', 'Product ID', 0);
        $rows = $this->db->all(
            "SELECT m.id,m.delta,m.note,m.occurred_at,p.sku,p.name FROM stock_movements m JOIN products p ON p.id=m.product_id
             WHERE m.occurred_at>=CAST(? AS date) AND m.occurred_at<CAST(? AS date)+1
             AND (CAST(? AS bigint)=0 OR m.product_id=?) ORDER BY m.occurred_at DESC,m.id DESC LIMIT 100",
            [$from, $to, $product, $product]
        );
        $balances = $this->db->all('SELECT id,sku,name,stock,threshold,active FROM products ORDER BY active DESC,(stock<=threshold) DESC,name');
        return compact('from', 'to', 'product', 'rows', 'balances')
            + ['products'=>(new Catalog($this->db))->options(), 'filterProducts'=>(new Catalog($this->db))->options(false)];
    }

    public function sales(array $query): array
    {
        [$from, $to] = Input::period($query);
        $rows = $this->db->all(
            'SELECT s.id,s.sold_on,s.source,sum(i.quantity) AS quantity,sum(i.quantity::numeric*i.unit_cents) AS total
             FROM sales s JOIN sale_items i ON i.sale_id=s.id WHERE s.sold_on BETWEEN ? AND ?
             GROUP BY s.id ORDER BY s.sold_on DESC,s.id DESC LIMIT 100', [$from, $to]
        );
        $detail = isset($query['id']) ? $this->db->one(
            'SELECT id,sold_on,source,external_ref FROM sales WHERE id=?', [Input::integer($query['id'], 'Sale ID')]
        ) : null;
        if (isset($query['id']) && !$detail) {
            throw new DomainException('Sale not found.');
        }
        $items = $detail ? $this->db->all(
            'SELECT p.sku,p.name,i.quantity,i.unit_cents,i.quantity::numeric*i.unit_cents AS total
             FROM sale_items i JOIN products p ON p.id=i.product_id WHERE i.sale_id=? ORDER BY p.name', [$detail['id']]
        ) : [];
        return compact('from', 'to', 'rows', 'detail', 'items') + ['products'=>(new Catalog($this->db))->options()];
    }
}
