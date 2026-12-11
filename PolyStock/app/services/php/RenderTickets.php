<?php
declare(strict_types=1);

namespace PolyStock;

final class RenderTickets
{
    public function __construct(private Db $db) {}

    public function issue(string $page, array $payload): string
    {
        $ticket = bin2hex(random_bytes(32));
        $this->db->run('DELETE FROM render_tickets WHERE expires_at < now()');
        $this->db->run(
            "INSERT INTO render_tickets VALUES (?, ?, ?, now() + interval '20 seconds')",
            [hash('sha256', $ticket), $page, json_encode($payload, JSON_THROW_ON_ERROR)]
        );
        return $ticket;
    }

    public function take(string $page, string $ticket): ?array
    {
        if (!preg_match('/\A[0-9a-f]{64}\z/', $ticket)) {
            return null;
        }
        $record = $this->db->one(
            "DELETE FROM render_tickets WHERE digest=? AND expires_at>now() AND page=? RETURNING page,payload",
            [hash('sha256', $ticket), $page]
        );
        return $record ? ['page' => $record['page']] + json_decode($record['payload'], true, flags: JSON_THROW_ON_ERROR) : null;
    }
}
