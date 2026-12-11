<?php
declare(strict_types=1);

$directory = dirname(__DIR__) . '/storage';
umask(0077);
$temporary = tempnam($directory, 'worker-');
if ($temporary === false || dirname($temporary) !== $directory) {
    throw new RuntimeException('Cannot create a private worker configuration file.');
}
$settings = [];
foreach (['PGHOST','PGPORT','PGDATABASE','PGUSER','PGPASSWORD'] as $name) {
    $value = getenv($name);
    if ($value !== false && $value !== '') {
        $settings[$name] = $value;
    }
}
if (file_put_contents($temporary, json_encode($settings, JSON_THROW_ON_ERROR)) === false
    || !rename($temporary, $directory . '/worker-db.json')) {
    unlink($temporary);
    throw new RuntimeException('Cannot publish the private worker configuration.');
}
pcntl_exec($argv[1] ?? '/usr/local/bin/poly', ['dev']);
throw new RuntimeException('Cannot launch the PolyFramework executable.');
