<?php
declare(strict_types=1);

namespace PolyStock;

use PDO;
use Throwable;

final class Db
{
    private PDO $pdo;

    public function __construct()
    {
        $file = dirname(__DIR__, 3) . '/storage/worker-db.json';
        $settings = is_file($file) ? json_decode(file_get_contents($file), true, flags: JSON_THROW_ON_ERROR) : [];
        $setting = static fn(string $name, string $fallback): string => (getenv($name) ?: ($settings[$name] ?? $fallback));
        $host = $setting('PGHOST', '127.0.0.1');
        $port = $setting('PGPORT', '5432');
        $database = $setting('PGDATABASE', 'polystock');
        $this->pdo = new PDO(
            "pgsql:host=$host;port=$port;dbname=$database;connect_timeout=3",
            $setting('PGUSER', 'polystock'),
            $setting('PGPASSWORD', ''),
            [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::ATTR_EMULATE_PREPARES => false,
            ],
        );
        $this->pdo->exec("SET TIME ZONE 'UTC'; SET statement_timeout = '3500ms'; SET lock_timeout = '2500ms'");
    }

    private function query(string $sql, array $params): \PDOStatement
    {
        $statement = $this->pdo->prepare($sql);
        $statement->execute($params);
        return $statement;
    }

    public function all(string $sql, array $params = []): array
    {
        return $this->query($sql, $params)->fetchAll();
    }

    public function one(string $sql, array $params = []): ?array
    {
        return $this->query($sql, $params)->fetch() ?: null;
    }

    public function run(string $sql, array $params = []): void
    {
        $this->query($sql, $params);
    }

    public function script(string $sql): void
    {
        $this->pdo->exec($sql);
    }

    public function transaction(callable $work): mixed
    {
        $this->pdo->beginTransaction();
        try {
            $result = $work();
            $this->pdo->commit();
            return $result;
        } catch (Throwable $error) {
            $this->pdo->rollBack();
            throw $error;
        }
    }
}
