<?php
declare(strict_types=1);

require __DIR__ . '/../../services/php/csv_upload.php';

$method = $_SERVER['REQUEST_METHOD'];
$uri = $_SERVER['REQUEST_URI'];
$path = explode('?', $uri, 2)[0];

if ($path === '/upload' && $method === 'POST') {
    try {
        $dataset = saveCsvUpload($_FILES['csv'] ?? null, dirname(__DIR__, 3) . '/storage');
        header('Location: /dashboard/' . $dataset, true, 303);
    } catch (DomainException $error) {
        header('Location: /?upload=' . $error->getMessage(), true, 303);
    } catch (RuntimeException $error) {
        error_log($error->getMessage());
        header('Location: /?upload=storage', true, 303);
    }
    return;
}

if ($method !== 'GET' && $method !== 'HEAD') {
    header('Allow: ' . ($path === '/upload' ? 'POST' : 'GET, HEAD'));
    http_response_code(405);
    return;
}

$upstream = getenv('POLY_UPSTREAM') ?: 'http://127.0.0.1:8082';
$context = stream_context_create(['http' => [
    'method' => $method,
    'ignore_errors' => true,
    'follow_location' => 0,
    'timeout' => 10,
]]);
$response = @fopen($upstream . '/' . ltrim($uri, '/'), 'rb', false, $context);
if ($response === false) {
    http_response_code(502);
    header('Content-Type: text/plain; charset=UTF-8');
    echo "PolyFramework is unavailable. Start it with poly dev.";
    return;
}

$metadata = stream_get_meta_data($response);
foreach ($metadata['wrapper_data'] as $line) {
    if (preg_match('/^HTTP\/\S+ (\d{3})/', $line, $match)) {
        http_response_code((int) $match[1]);
    } elseif (preg_match('/^(Content-Type|Cache-Control|Last-Modified|ETag|Allow): /i', $line)) {
        header($line);
    }
}
if ($method === 'GET') {
    fpassthru($response);
}
fclose($response);
