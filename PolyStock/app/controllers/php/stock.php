<?php
declare(strict_types=1);

use PolyFramework\Worker;
use PolyStock\Catalog;
use PolyStock\CsvImports;
use PolyStock\Db;
use PolyStock\RenderTickets;
use PolyStock\Reports;
use PolyStock\Stock;

require dirname(__DIR__, 3) . '/vendor/autoload.php';
require getenv('POLY_SDK_ROOT') . '/php/Worker.php';

$actions = ['stock.health' => static fn(array $path): array => Worker::view('health', [])];
foreach (['login','register','dashboard','products','suppliers','inventory','sales','imports','reports'] as $page) {
    $actions['stock.' . $page] = static function (array $path) use ($page): array {
        try {
            return stockPage($page, $path['ticket']);
        } catch (Throwable $error) {
            fwrite(STDERR, "PolyStock $page failed: " . get_class($error) . ' (' . $error->getCode() . ")\n");
            throw $error;
        }
    };
}

function stockPage(string $page, string $ticket): array
{
    $db = new Db();
    $context = (new RenderTickets($db))->take($page, $ticket);
    if (!$context || (!in_array($page, ['login','register'], true) && empty($context['user']))) {
        return Worker::view('denied', []);
    }
    $query = $context['query'];
    try {
        $data = match ($page) {
            'dashboard' => (new Reports($db))->dashboard($query),
            'products' => (new Catalog($db))->products($query),
            'suppliers' => (new Catalog($db))->suppliers($query),
            'inventory' => (new Stock($db))->inventory($query),
            'sales' => (new Stock($db))->sales($query),
            'imports' => (new CsvImports($db))->page($context['preview']),
            'reports' => (new Reports($db))->report($query, 50),
            default => [],
        };
    } catch (DomainException $error) {
        $data = ['inputError'=>$error->getMessage()];
    }
    return Worker::view('workspace', [
        'page'=>$page,
        'name'=>$context['user']['name'] ?? '',
        'model'=>json_encode(['page'=>$page,'csrf'=>$context['csrf'],'flash'=>$context['flash'],'data'=>$data], JSON_INVALID_UTF8_SUBSTITUTE | JSON_THROW_ON_ERROR),
    ]);
}

Worker::serve($actions);
