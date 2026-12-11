<?php
declare(strict_types=1);

use PolyStock\Db;

require dirname(__DIR__) . '/vendor/autoload.php';

$db = new Db();
$db->run("SELECT pg_advisory_lock(181139204)");
try {
    $db->script('CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())');
    foreach (glob(__DIR__ . '/migrations/*.sql') as $file) {
        $version = basename($file);
        if ($db->one('SELECT version FROM schema_migrations WHERE version = ?', [$version])) {
            continue;
        }
        $db->transaction(function () use ($db, $file, $version): void {
            $db->script(file_get_contents($file));
            $db->run('INSERT INTO schema_migrations(version) VALUES (?)', [$version]);
        });
        echo "Applied $version\n";
    }
} finally {
    $db->run("SELECT pg_advisory_unlock(181139204)");
}
