<?php
declare(strict_types=1);

function saveCsvUpload(?array $upload, string $storage): string
{
    if ($upload === null) {
        throw new DomainException('missing');
    }
    if ($upload['error'] === UPLOAD_ERR_INI_SIZE || $upload['error'] === UPLOAD_ERR_FORM_SIZE) {
        throw new DomainException('size');
    }
    if ($upload['error'] !== UPLOAD_ERR_OK) {
        throw new DomainException('missing');
    }
    if ($upload['size'] > 5 * 1024 * 1024) {
        throw new DomainException('size');
    }
    if ($upload['size'] === 0 || strtolower(pathinfo($upload['name'], PATHINFO_EXTENSION)) !== 'csv') {
        throw new DomainException('format');
    }

    $dataset = bin2hex(random_bytes(16));
    if (!move_uploaded_file($upload['tmp_name'], $storage . '/' . $dataset . '.csv')) {
        throw new RuntimeException('Unable to save the uploaded CSV.');
    }
    return $dataset;
}
