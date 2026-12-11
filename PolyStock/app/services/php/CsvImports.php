<?php
declare(strict_types=1);

namespace PolyStock;

use DomainException;

final class CsvImports
{
    private const HEADERS = [
        'products' => ['sku', 'name', 'description', 'category', 'cost', 'price', 'threshold'],
        'sales' => ['sale_ref', 'date', 'sku', 'quantity', 'unit_price'],
    ];
    private const CSV_ROW = '/\A(?:"(?:[^"]|"")*"|[^",]*)(?:,(?:"(?:[^"]|"")*"|[^",]*))*\z/';

    public function __construct(private Db $db) {}

    public function preview(mixed $kind, ?array $upload): array
    {
        if (!is_string($kind) || !isset(self::HEADERS[$kind])) {
            throw new DomainException('Choose a product or sales CSV.');
        }
        if (!$upload || $upload['error'] !== UPLOAD_ERR_OK || !is_uploaded_file($upload['tmp_name']) || $upload['size'] > 262144) {
            throw new DomainException('Upload a CSV file no larger than 256 KiB.');
        }
        return $this->parse($kind, file_get_contents($upload['tmp_name'], false, null, 0, 262145));
    }

    private function parse(string $kind, string $contents): array
    {
        $contents = preg_replace('/\A\xEF\xBB\xBF/', '', $contents);
        if (!preg_match('//u', $contents) || str_contains($contents, "\0")) {
            throw new DomainException('The CSV must be UTF-8 text.');
        }
        $lines = preg_split('/\r\n|\n|\r/', rtrim($contents, "\r\n"));
        if (count($lines) < 2 || count($lines) > 101) {
            throw new DomainException('Include one to 100 data rows below the header.');
        }
        $header = str_getcsv(array_shift($lines), escape: '');
        if ($header !== self::HEADERS[$kind]) {
            throw new DomainException('Expected header: ' . implode(',', self::HEADERS[$kind]));
        }
        $catalog = new Catalog($this->db);
        $categoryIds = array_column($catalog->categories(), 'id', 'name');
        $rows = $errors = $seen = $dates = [];
        foreach ($lines as $offset => $line) {
            $lineNumber = $offset + 2;
            try {
                if (strlen($line) > 4096 || !preg_match(self::CSV_ROW, $line)) {
                    throw new DomainException('Use one correctly quoted record per line, up to 4,096 bytes.');
                }
                $values = str_getcsv($line, escape: '');
                if (count($values) !== count($header)) {
                    throw new DomainException('Column count does not match the header.');
                }
                $data = array_combine($header, $values);
                if ($kind === 'products') {
                    $data['category_id'] = $categoryIds[$data['category']] ?? null;
                    if (!$data['category_id']) {
                        throw new DomainException('Select a category name from the catalog.');
                    }
                    $fields = $catalog->productFields($data);
                    $key = $fields[0];
                    if ($this->db->one('SELECT id FROM products WHERE sku=?', [$key])) {
                        throw new DomainException('This SKU already exists.');
                    }
                } else {
                    $ref = Input::text($data['sale_ref'], 'sale reference', 80);
                    $date = Input::date($data['date']);
                    if ($date > gmdate('Y-m-d')) {
                        throw new DomainException('Historical sales cannot have a future date.');
                    }
                    if (isset($dates[$ref]) && $dates[$ref] !== $date) {
                        throw new DomainException('Every line in a sale must have the same date.');
                    }
                    if ($this->db->one('SELECT id FROM sales WHERE external_ref=?', [$ref])) {
                        throw new DomainException('This sale reference already exists.');
                    }
                    $sku = strtoupper(Input::text($data['sku'], 'SKU', 40));
                    $product = $this->db->one('SELECT id FROM products WHERE sku=?', [$sku]);
                    if (!$product) {
                        throw new DomainException('This SKU is missing from the catalog.');
                    }
                    $dates[$ref] = $date;
                    $fields = [$ref, $date, $product['id'], Input::integer($data['quantity'], 'Quantity'), Input::money($data['unit_price'], 'unit price'), $sku];
                    $key = $ref . "\0" . $sku;
                }
                if (isset($seen[$key])) {
                    throw new DomainException('This record duplicates a previous row.');
                }
                $seen[$key] = true;
                $rows[] = $fields;
            } catch (DomainException $error) {
                $errors[] = ['line'=>$lineNumber, 'message'=>$error->getMessage()];
            }
        }
        return ['kind'=>$kind, 'rows'=>$rows, 'errors'=>$errors, 'token'=>bin2hex(random_bytes(24))];
    }

    public function confirm(array $preview, int $userId): int
    {
        if ($preview['errors'] || !$preview['rows']) {
            throw new DomainException('Correct the rows reported in the preview and upload again.');
        }
        return $this->db->transaction(function () use ($preview, $userId): int {
            if ($preview['kind'] === 'products') {
                $catalog = new Catalog($this->db);
                foreach ($preview['rows'] as $fields) {
                    $catalog->insertProduct($fields);
                }
            } else {
                $sales = [];
                foreach ($preview['rows'] as [$ref, $date, $productId, $quantity, $unit, $sku]) {
                    if (!$this->db->one('SELECT id FROM products WHERE id=? AND sku=? FOR SHARE', [$productId, $sku])) {
                        throw new DomainException('A product changed after the preview. Upload the file again.');
                    }
                    $sales[$ref] ??= $this->db->one(
                        "INSERT INTO sales(external_ref,sold_on,source,user_id) VALUES (?,?,'import',?) RETURNING id",
                        [$ref,$date,$userId]
                    )['id'];
                    $this->db->run('INSERT INTO sale_items VALUES (?,?,?,?)', [$sales[$ref], $productId, $quantity, $unit]);
                }
            }
            $count = count($preview['rows']);
            $this->db->run('INSERT INTO import_history(user_id,kind,records) VALUES (?,?,?)', [$userId, $preview['kind'], $count]);
            return $count;
        });
    }

    public function page(?array $preview): array
    {
        return [
            'headers'=>self::HEADERS,
            'preview'=>$preview,
            'history'=>$this->db->all('SELECT kind,records,imported_at FROM import_history ORDER BY id DESC LIMIT 25'),
        ];
    }
}
