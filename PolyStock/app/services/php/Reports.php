<?php
declare(strict_types=1);

namespace PolyStock;

use DomainException;

final class Reports
{
    public function __construct(private Db $db) {}

    public function dashboard(array $query): array
    {
        [$from, $to] = Input::period($query);
        $stock = $this->db->one(
            'SELECT count(*) AS products,coalesce(sum(stock::numeric*cost_cents),0) AS value,
             count(*) FILTER(WHERE stock<=threshold) AS low FROM products WHERE active'
        );
        $sales = $this->db->one(
            'SELECT count(DISTINCT s.id) AS sales,coalesce(sum(i.quantity::numeric*i.unit_cents),0) AS revenue
             FROM sales s JOIN sale_items i ON i.sale_id=s.id WHERE s.sold_on BETWEEN ? AND ?', [$from, $to]
        );
        $series = $this->db->all(
            "SELECT days.day::date AS day, coalesce(totals.revenue,0) AS revenue
             FROM generate_series(CAST(? AS date),CAST(? AS date),'1 day') days(day)
             LEFT JOIN (
                SELECT s.sold_on,sum(i.quantity::numeric*i.unit_cents) AS revenue
                FROM sales s JOIN sale_items i ON i.sale_id=s.id WHERE s.sold_on BETWEEN ? AND ? GROUP BY s.sold_on
             ) totals ON totals.sold_on=days.day::date ORDER BY days.day", [$from,$to,$from,$to]
        );
        $categories = $this->db->all(
            'SELECT c.name,count(p.id) AS total FROM categories c LEFT JOIN products p ON p.category_id=c.id AND p.active
             GROUP BY c.id ORDER BY c.name'
        );
        $top = $this->db->all(
            'SELECT p.sku,p.name,sum(i.quantity) AS units,sum(i.quantity::numeric*i.unit_cents) AS revenue
             FROM sales s JOIN sale_items i ON i.sale_id=s.id JOIN products p ON p.id=i.product_id
             WHERE s.sold_on BETWEEN ? AND ? GROUP BY p.id ORDER BY units DESC,p.name LIMIT 6', [$from, $to]
        );
        $low = $this->db->all('SELECT sku,name,stock,threshold FROM products WHERE active AND stock<=threshold ORDER BY stock,name LIMIT 8');
        $suggestions = $this->db->all(
            'SELECT p.sku,p.name,f.predicted_28d,f.suggested_units,f.as_of
             FROM forecasts f JOIN products p ON p.id=f.product_id
             WHERE p.active AND f.suggested_units>0 AND f.as_of=(SELECT max(as_of) FROM forecasts)
             ORDER BY f.suggested_units DESC,p.name LIMIT 8'
        );
        $forecast = $this->db->one('SELECT max(as_of) AS as_of FROM forecasts')['as_of'];
        return ['from'=>$from, 'to'=>$to, 'metrics'=>$stock+$sales, 'series'=>$series, 'categories'=>$categories, 'top'=>$top, 'low'=>$low, 'suggestions'=>$suggestions, 'forecast'=>$forecast];
    }

    public function report(array $params, int $limit = 5000): array
    {
        [$from, $to] = Input::period($params);
        $kind = $params['kind'] ?? 'sales';
        if ($kind === 'sales') {
            $headers = ['Sale ID', 'Date', 'Source', 'Units', 'Revenue (USD)'];
            $rows = $this->db->all(
                'SELECT s.id,s.sold_on,s.source,sum(i.quantity) AS units,(sum(i.quantity::numeric*i.unit_cents)/100)::numeric(24,2) AS revenue
                 FROM sales s JOIN sale_items i ON i.sale_id=s.id WHERE s.sold_on BETWEEN ? AND ?
                 GROUP BY s.id ORDER BY s.sold_on DESC,s.id DESC LIMIT ?', [$from, $to, $limit + 1]
            );
        } elseif ($kind === 'inventory') {
            $headers = ['SKU', 'Product', 'Current stock', 'Minimum', 'Received', 'Issued', 'Value (USD)'];
            $rows = $this->db->all(
                'SELECT p.sku,p.name,p.stock,p.threshold,coalesce(sum(m.delta) FILTER (WHERE m.delta>0),0) AS received,
                 coalesce(-sum(m.delta) FILTER (WHERE m.delta<0),0) AS issued,
                 (p.stock::numeric*p.cost_cents/100)::numeric(24,2) AS value
                 FROM products p LEFT JOIN stock_movements m ON m.product_id=p.id
                   AND m.occurred_at>=CAST(? AS date) AND m.occurred_at<CAST(? AS date)+1
                 GROUP BY p.id ORDER BY p.name,p.id LIMIT ?', [$from, $to, $limit + 1]
            );
        } else {
            throw new DomainException('Choose a sales or inventory report.');
        }
        $hasMore = count($rows) > $limit;
        if ($hasMore) {
            array_pop($rows);
        }
        return compact('kind', 'from', 'to', 'headers', 'hasMore') + ['rows'=>array_map('array_values', $rows)];
    }

    public function download(array $query, string $format): string
    {
        $report = $this->report($query);
        if ($report['hasMore']) {
            throw new DomainException('The report exceeds 5,000 rows. Choose a shorter period.');
        }
        if ($format === 'csv') {
            $file = fopen('php://temp', 'w+b');
            foreach ([$report['headers'], ...$report['rows']] as $row) {
                fputcsv($file, array_map(static function (mixed $value): string {
                    $text = (string)$value;
                    return preg_match('/^(?:[\x00-\x20]*[=+@-]|[\t\r\n])/', $text) ? "'" . $text : $text;
                }, $row), escape: '');
            }
            rewind($file);
            $result = stream_get_contents($file);
            fclose($file);
            return $result;
        }
        require '/usr/share/php/fpdf/fpdf.php';
        $pdf = new \FPDF('L', 'mm', 'A4');
        $pdf->SetMargins(12, 12);
        $pdf->SetAutoPageBreak(true, 12);
        $pdf->AddPage();
        $pdf->SetFont('Helvetica', 'B', 17);
        $pdf->Cell(0, 10, 'PolyStock | ' . ucfirst($report['kind']) . ' report', 0, 1);
        $pdf->SetFont('Helvetica', '', 10);
        $pdf->Cell(0, 7, $report['from'] . ' to ' . $report['to'], 0, 1);
        $widths = $report['kind'] === 'sales' ? [40,51,46,46,56] : [37,65,35,29,25,25,48];
        $drawHeader = static function () use ($pdf, $report, $widths): void {
            $pdf->SetFont('Helvetica', 'B', 9);
            foreach ($report['headers'] as $index => $value) {
                $pdf->Cell($widths[$index], 7, $value, 1);
            }
            $pdf->Ln();
            $pdf->SetFont('Helvetica', '', 9);
        };
        $drawHeader();
        foreach ($report['rows'] as $row) {
            if ($pdf->GetY() > 189) {
                $pdf->AddPage();
                $drawHeader();
            }
            foreach ($row as $index => $value) {
                $text = iconv('UTF-8', 'Windows-1252//TRANSLIT', (string)$value) ?: (string)$value;
                if ($pdf->GetStringWidth($text) > $widths[$index] - 3) {
                    while ($pdf->GetStringWidth($text . '...') > $widths[$index] - 3) {
                        $text = substr($text, 0, -1);
                    }
                    $text .= '...';
                }
                $pdf->Cell($widths[$index], 6, $text, 1);
            }
            $pdf->Ln();
        }
        return $pdf->Output('S');
    }
}
