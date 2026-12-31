<?php
declare(strict_types=1);
function isCommerce(): bool { return false; }
function resultName(): string { return 'extracted.txt'; }
function resultType(): string { return 'text/plain'; }
function prepareInput($r): array|\PolyFramework\Response {
    $label=trim($r->headers->get('X-Label',''));
    if ($label===''||strlen($label)>80||!preg_match('/^[a-zA-Z0-9 ._-]+$/D',$label)) return problem('Invalid title',400);
    if ($r->mediaType!=='application/pdf'||$r->size<1||$r->size>8*1024*1024) return problem('Invalid file type or size',415);
    $file=$r->resource(); $stream=$file->open(); $hash=hash_init('sha256'); hash_update_stream($hash,$stream); fclose($stream);
    return [$label,hash_final($hash),0,['file'=>$file]];
}
