<?php
declare(strict_types=1);

namespace PolyStock;

use DomainException;

final class Input
{
    public static function text(mixed $value, string $label, int $max, bool $required = true): string
    {
        $text = is_string($value) ? trim($value) : '';
        if (($required && $text === '') || strlen($text) > $max || !preg_match('//u', $text) || str_contains($text, "\0")) {
            throw new DomainException("Enter a valid $label (up to $max bytes).");
        }
        return $text;
    }

    public static function integer(mixed $value, string $label, int $min = 1, int $max = 1_000_000): int
    {
        $number = is_scalar($value) ? filter_var($value, FILTER_VALIDATE_INT, ['options' => ['min_range' => $min, 'max_range' => $max]]) : false;
        if ($number === false) {
            throw new DomainException("$label must be a whole number between $min and $max.");
        }
        return $number;
    }

    public static function money(mixed $value, string $label): int
    {
        if (!is_string($value) || !preg_match('/\A(\d{1,7})(?:\.(\d{1,2}))?\z/', trim($value), $matches)) {
            throw new DomainException("Enter a valid $label with up to two decimal places.");
        }
        return (int)$matches[1] * 100 + (int)str_pad($matches[2] ?? '', 2, '0');
    }

    public static function date(mixed $value): string
    {
        if (!is_string($value) || !preg_match('/\A\d{4}-\d{2}-\d{2}\z/', $value)) {
            throw new DomainException('Enter a date in YYYY-MM-DD format.');
        }
        [$year, $month, $day] = array_map('intval', explode('-', $value));
        if (!checkdate($month, $day, $year)) {
            throw new DomainException('Enter a valid calendar date.');
        }
        return $value;
    }

    public static function period(array $input): array
    {
        $today = new \DateTimeImmutable('today', new \DateTimeZone('UTC'));
        $start = self::date($input['from'] ?? $today->modify('-29 days')->format('Y-m-d'));
        $end = self::date($input['to'] ?? $today->format('Y-m-d'));
        if ($start > $end || (new \DateTimeImmutable($start))->diff(new \DateTimeImmutable($end))->days > 366) {
            throw new DomainException('Choose an ordered period of up to 367 days.');
        }
        return [$start, $end];
    }
}
