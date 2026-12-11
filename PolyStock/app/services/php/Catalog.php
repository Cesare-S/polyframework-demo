<?php
declare(strict_types=1);

namespace PolyStock;

use DomainException;

final class Catalog
{
    public function __construct(private Db $db) {}

    public function categories(): array
    {
        return $this->db->all('SELECT id,name FROM categories ORDER BY name');
    }

    public function options(bool $activeOnly = true): array
    {
        return $this->db->all('SELECT id,sku,name,stock FROM products ' . ($activeOnly ? 'WHERE active ' : '') . 'ORDER BY name,id');
    }

    public function products(array $query): array
    {
        $search = Input::text($query['q'] ?? '', 'search', 100, false);
        $category = Input::integer($query['category'] ?? '0', 'Category', 0);
        $page = Input::integer($query['page'] ?? '1', 'Page', 1, 100000);
        $sort = is_string($query['sort'] ?? null) ? $query['sort'] : 'name';
        $order = ['name'=>'p.name', 'sku'=>'p.sku', 'stock'=>'p.stock', 'price'=>'p.price_cents DESC'][$sort] ?? 'p.name';
        $where = "WHERE (position(lower(?) in lower(p.name))>0 OR position(lower(?) in lower(p.sku))>0)
                   AND (CAST(? AS bigint)=0 OR p.category_id=?)";
        $params = [$search, $search, $category, $category];
        $total = (int)$this->db->one("SELECT count(*) AS total FROM products p $where", $params)['total'];
        $pages = max(1, (int)ceil($total / 12));
        $page = min($page, $pages);
        $rows = $this->db->all(
            "SELECT p.*,c.name AS category FROM products p JOIN categories c ON c.id=p.category_id
             $where ORDER BY $order,p.id LIMIT 12 OFFSET ?", [...$params, ($page - 1) * 12]
        );
        $edit = isset($query['edit']) ? $this->db->one(
            'SELECT * FROM products WHERE id=?', [Input::integer($query['edit'], 'Product ID')]
        ) : null;
        return compact('rows', 'total', 'page', 'pages', 'search', 'category', 'sort', 'edit')
            + ['categories' => $this->categories()];
    }

    public function productFields(array $data): array
    {
        $sku = strtoupper(Input::text($data['sku'] ?? null, 'SKU', 40));
        if (!preg_match('/\A[A-Z0-9][A-Z0-9._-]*\z/', $sku)) {
            throw new DomainException('Use letters, numbers, dots, underscores or hyphens for the SKU.');
        }
        $category = Input::integer($data['category_id'] ?? null, 'Category');
        if (!$this->db->one('SELECT id FROM categories WHERE id=?', [$category])) {
            throw new DomainException('Select an existing category.');
        }
        return [
            $sku,
            Input::text($data['name'] ?? null, 'name', 120),
            Input::text($data['description'] ?? '', 'description', 2000, false),
            $category,
            Input::money($data['cost'] ?? null, 'purchase price'),
            Input::money($data['price'] ?? null, 'sale price'),
            Input::integer($data['threshold'] ?? null, 'Minimum stock', 0),
        ];
    }

    public function saveProduct(array $data): void
    {
        $fields = $this->productFields($data);
        if (!empty($data['id'])) {
            $id = Input::integer($data['id'], 'Product ID');
            if (!$this->db->one(
                'UPDATE products SET sku=?,name=?,description=?,category_id=?,cost_cents=?,price_cents=?,threshold=? WHERE id=? RETURNING id',
                [...$fields, $id]
            )) {
                throw new DomainException('Product not found.');
            }
        } else {
            $this->insertProduct($fields);
        }
    }

    public function insertProduct(array $fields): void
    {
        $this->db->run('INSERT INTO products(sku,name,description,category_id,cost_cents,price_cents,threshold) VALUES (?,?,?,?,?,?,?)', $fields);
    }

    public function deactivateProduct(array $data): void
    {
        $this->db->run('UPDATE products SET active=false WHERE id=?', [Input::integer($data['id'] ?? null, 'Product ID')]);
    }

    public function suppliers(array $query): array
    {
        $rows = $this->db->all(
            'SELECT s.*,count(ps.product_id) AS products FROM suppliers s LEFT JOIN product_suppliers ps ON ps.supplier_id=s.id
             GROUP BY s.id ORDER BY s.name'
        );
        $edit = isset($query['edit']) ? $this->db->one(
            'SELECT * FROM suppliers WHERE id=?', [Input::integer($query['edit'], 'Supplier ID')]
        ) : null;
        $supplied = $edit ? $this->db->all(
            'SELECT p.id,p.sku,p.name FROM products p JOIN product_suppliers ps ON ps.product_id=p.id
             WHERE ps.supplier_id=? ORDER BY p.name', [$edit['id']]
        ) : [];
        return compact('rows', 'edit', 'supplied') + ['products' => $this->options()];
    }

    public function saveSupplier(array $data): void
    {
        $email = Input::text($data['email'] ?? null, 'email', 254);
        if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
            throw new DomainException('Enter a valid supplier email.');
        }
        $fields = [Input::text($data['name'] ?? null, 'supplier name', 120), $email, Input::text($data['phone'] ?? '', 'phone', 40, false)];
        if (!empty($data['id'])) {
            if (!$this->db->one('UPDATE suppliers SET name=?,email=?,phone=? WHERE id=? RETURNING id', [...$fields, Input::integer($data['id'], 'Supplier ID')])) {
                throw new DomainException('Supplier not found.');
            }
        } else {
            $this->db->run('INSERT INTO suppliers(name,email,phone) VALUES (?,?,?)', $fields);
        }
    }

    public function deactivateSupplier(array $data): void
    {
        $this->db->run('UPDATE suppliers SET active=false WHERE id=?', [Input::integer($data['id'] ?? null, 'Supplier ID')]);
    }

    public function linkSupplier(array $data, bool $remove): void
    {
        $supplier = Input::integer($data['supplier_id'] ?? null, 'Supplier ID');
        $product = Input::integer($data['product_id'] ?? null, 'Product ID');
        if ($remove) {
            $this->db->run('DELETE FROM product_suppliers WHERE product_id=? AND supplier_id=?', [$product, $supplier]);
            return;
        }
        $this->db->transaction(function () use ($product, $supplier): void {
            if (!$this->db->one('SELECT id FROM products WHERE id=? AND active FOR UPDATE', [$product])
                || !$this->db->one('SELECT id FROM suppliers WHERE id=? AND active FOR UPDATE', [$supplier])) {
                throw new DomainException('Choose an active product and supplier.');
            }
            $this->db->run('INSERT INTO product_suppliers VALUES (?,?) ON CONFLICT DO NOTHING', [$product, $supplier]);
        });
    }
}
