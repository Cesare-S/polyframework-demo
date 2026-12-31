<?php
declare(strict_types=1);
function isCommerce(): bool { return true; }
function resultName(): string { return 'receipt.json'; }
function resultType(): string { return 'application/json'; }
function prepareInput($r): array|\PolyFramework\Response {
    $a=(array)$r->json(); $qty=$a['qty']??null;
    if (!is_int($qty)||$qty<1||$qty>10) return problem('Invalid quantity',400);
    return ['Order of '.$qty.' units',hash('sha256',(string)$qty),$qty,['qty'=>$qty]];
}
