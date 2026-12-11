<?php
declare(strict_types=1);

use PolyStock\Input;

require dirname(__DIR__, 2) . '/app/services/php/Input.php';

$expect = static function (bool $result): void {
    if (!$result) {
        throw new RuntimeException('Unexpected valid input result.');
    }
};
$reject = static function (callable $work): void {
    try {
        $work();
    } catch (DomainException) {
        return;
    }
    throw new RuntimeException('Expected validation to reject the input.');
};

$expect(Input::money('12.3', 'price') === 1230);
$expect(Input::money('0.01', 'price') === 1);
$expect(Input::integer('0', 'stock', 0) === 0);
$expect(Input::date('2024-02-29') === '2024-02-29');
$reject(static fn() => Input::money('1e3', 'price'));
$reject(static fn() => Input::money('12.345', 'price'));
$reject(static fn() => Input::money('-1', 'price'));
$reject(static fn() => Input::integer(['1'], 'stock'));
$reject(static fn() => Input::date('2025-02-29'));
$reject(static fn() => Input::period(['from'=>'2026-03-10','to'=>'2026-03-01']));
$reject(static fn() => Input::text("a\0b", 'name', 20));
echo "PASS PHP amount, quantity, date and text validation\n";
