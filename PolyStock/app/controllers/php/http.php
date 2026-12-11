<?php
declare(strict_types=1);

use PolyStock\Auth;
use PolyStock\Catalog;
use PolyStock\CsvImports;
use PolyStock\Db;
use PolyStock\RenderTickets;
use PolyStock\Reports;
use PolyStock\Stock;

require dirname(__DIR__, 3) . '/vendor/autoload.php';

function redirectTo(string $path): never
{
    header('Location: ' . $path, true, 303);
    exit;
}

function failRequest(int $status, string $message): never
{
    http_response_code($status);
    header('Content-Type: text/plain; charset=UTF-8');
    echo $message, "\n";
    exit;
}

function polyRequest(string $path, string $method = 'GET'): array
{
    $upstream = rtrim(getenv('POLY_UPSTREAM') ?: 'http://127.0.0.1:8082', '/');
    $options = stream_context_create(['http'=>[
        'method'=>$method,
        'timeout'=>8,
        'ignore_errors'=>true,
        'follow_location'=>0,
        'header'=>"Connection: close\r\n",
    ]]);
    $stream = @fopen($upstream . $path, 'rb', false, $options);
    if (!$stream) {
        return [502, 'The PolyFramework service is unavailable.'];
    }
    $body = stream_get_contents($stream, 2_097_153);
    $meta = stream_get_meta_data($stream);
    fclose($stream);
    if ($meta['timed_out'] || $body === false || strlen($body) > 2_097_152) {
        return [502, 'The PolyFramework service returned an incomplete response.'];
    }
    $status = preg_match('/^HTTP\/\S+ (\d{3})/', $meta['wrapper_data'][0] ?? '', $match) ? (int)$match[1] : 502;
    return [$status, $body];
}

function renderPage(Db $db, string $page, array $context, string $method = 'GET'): array
{
    $ticket = (new RenderTickets($db))->issue($page, $context);
    $route = '/render/' . $page . '/' . $ticket;
    $result = polyRequest($route, $method);
    if ($method === 'GET') {
        foreach ([25_000, 75_000] as $delay) {
            if ($result[0] !== 503) {
                break;
            }
            usleep($delay);
            $result = polyRequest($route);
        }
    }
    return $result;
}

header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header("Content-Security-Policy: default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'");
header('Cache-Control: no-store');

$target = $_SERVER['REQUEST_URI'] ?? '/';
if (!str_starts_with($target, '/') || strlen($target) > 4096) {
    failRequest(400, 'Invalid request target.');
}
$path = explode('?', $target, 2)[0];
$method = $_SERVER['REQUEST_METHOD'];
if ($method === 'GET' && preg_match('~\A/(css|js)/[a-z][a-z0-9.-]*\.(css|js)\z~', $path, $asset)) {
    if ($asset[1] !== $asset[2]) {
        failRequest(404, 'Page not found.');
    }
    [$status, $body] = polyRequest($path);
    if ($status !== 200) {
        failRequest($status, 'Asset unavailable.');
    }
    header('Content-Type: ' . ($asset[2] === 'css' ? 'text/css' : 'text/javascript') . '; charset=UTF-8');
    header('Cache-Control: public, max-age=300');
    echo $body;
    exit;
}
if ($method === 'GET' && $path === '/healthz') {
    try {
        (new Db())->one('SELECT id FROM users LIMIT 1');
        [$status] = polyRequest('/healthz');
        failRequest($status === 200 ? 200 : 503, $status === 200 ? 'OK' : 'Framework unavailable.');
    } catch (Throwable) {
        failRequest(503, 'Database unavailable.');
    }
}

$pages = [
    '/'=>'dashboard', '/login'=>'login', '/register'=>'register',
    '/products'=>'products', '/suppliers'=>'suppliers', '/inventory'=>'inventory',
    '/sales'=>'sales', '/imports'=>'imports', '/reports'=>'reports', '/analytics'=>'analytics',
];
$downloads = ['/reports/csv'=>'csv', '/reports/pdf'=>'pdf'];
$postPages = ['/login','/register','/logout','/products','/suppliers','/inventory','/sales','/imports','/analytics'];
if (!isset($pages[$path]) && !isset($downloads[$path]) && $path !== '/logout') {
    failRequest(404, 'Page not found.');
}
if (!(($method === 'GET' && $path !== '/logout') || ($method === 'POST' && in_array($path, $postPages, true)))) {
    header('Allow: ' . ($path === '/logout' ? 'POST' : (in_array($path, $postPages, true) ? 'GET, POST' : 'GET')));
    failRequest(405, 'Method not allowed.');
}

try {
    Auth::session();
    $user = $_SESSION['user'] ?? null;
    $authPage = $path === '/login' || $path === '/register';
    if (!$user && !$authPage) {
        redirectTo('/login');
    }
    if ($user && $authPage) {
        redirectTo('/');
    }

    $db = new Db();
    if ($method === 'POST') {
        if ((int)($_SERVER['CONTENT_LENGTH'] ?? 0) > ($path === '/imports' ? 307200 : 16384)) {
            failRequest(413, 'Request is too large.');
        }
        $csrf = $_POST['csrf'] ?? null;
        if (!is_string($csrf) || !hash_equals($_SESSION['csrf'], $csrf)) {
            failRequest(403, 'The form expired. Reload the page and try again.');
        }
        if ($path === '/logout') {
            Auth::rotate();
            redirectTo('/login');
        }

        $destination = $path;
        try {
            $catalog = new Catalog($db);
            $stock = new Stock($db);
            $kind = $_POST['action'] ?? '';
            switch ($path) {
                case '/login':
                case '/register':
                    $user = (new Auth($db))->signIn($_POST, $_SERVER['REMOTE_ADDR'] ?? '', $path === '/register');
                    Auth::rotate();
                    $_SESSION['user'] = $user;
                    $destination = '/';
                    $message = 'Welcome, ' . $user['name'] . '.';
                    break;
                case '/products':
                    match ($kind) {
                        'save' => $catalog->saveProduct($_POST),
                        'deactivate' => $catalog->deactivateProduct($_POST),
                        default => throw new DomainException('Unknown product action.'),
                    };
                    if (!empty($_POST['id']) && is_string($_POST['id']) && ctype_digit($_POST['id'])) {
                        $destination .= '?edit=' . $_POST['id'];
                    }
                    $message = 'Product updated.';
                    break;
                case '/suppliers':
                    match ($kind) {
                        'save' => $catalog->saveSupplier($_POST),
                        'deactivate' => $catalog->deactivateSupplier($_POST),
                        'link', 'unlink' => $catalog->linkSupplier($_POST, $kind === 'unlink'),
                        default => throw new DomainException('Unknown supplier action.'),
                    };
                    $id = $_POST['supplier_id'] ?? $_POST['id'] ?? '';
                    if (is_string($id) && ctype_digit($id)) {
                        $destination .= '?edit=' . $id;
                    }
                    $message = 'Supplier updated.';
                    break;
                case '/inventory':
                    $stock->movement($_POST, $user['id']);
                    $message = 'Stock movement recorded.';
                    break;
                case '/sales':
                    $destination .= '?id=' . $stock->sell($_POST, $user['id']);
                    $message = 'Sale recorded and stock updated.';
                    break;
                case '/imports':
                    $imports = new CsvImports($db);
                    if ($kind === 'preview') {
                        unset($_SESSION['preview']);
                        $_SESSION['preview'] = ['expires'=>time() + 900] + $imports->preview($_POST['kind'] ?? null, $_FILES['csv'] ?? null);
                        $message = 'Review the preview before importing.';
                    } elseif ($kind === 'confirm') {
                        $preview = $_SESSION['preview'] ?? null;
                        $token = $_POST['token'] ?? null;
                        if (!$preview || time() > $preview['expires'] || !is_string($token) || !hash_equals($preview['token'], $token)) {
                            throw new DomainException('The preview expired. Upload the file again.');
                        }
                        $message = $imports->confirm($preview, $user['id']) . ' rows imported.';
                        unset($_SESSION['preview']);
                    } else {
                        throw new DomainException('Unknown import action.');
                    }
                    break;
                case '/analytics':
                    [$status] = renderPage($db, 'analytics', ['user'=>$user,'csrf'=>$_SESSION['csrf'],'flash'=>null,'refresh'=>true], 'POST');
                    if ($status !== 200) {
                        throw new DomainException('The analytics worker could not refresh forecasts. Try again after checking the framework logs.');
                    }
                    $message = 'Forecasts refreshed.';
                    break;
            }
            $_SESSION['flash'] = ['kind'=>'success','message'=>$message];
        } catch (DomainException $error) {
            $_SESSION['flash'] = ['kind'=>'error','message'=>$error->getMessage()];
        } catch (PDOException $error) {
            if ($error->getCode() !== '23505') {
                throw $error;
            }
            $_SESSION['flash'] = ['kind'=>'error','message'=>'A record with the same identifier already exists.'];
        }
        redirectTo($destination);
    }

    if (isset($downloads[$path])) {
        session_write_close();
        $format = $downloads[$path];
        $document = (new Reports($db))->download($_GET, $format);
        header('Content-Type: ' . ($format === 'csv' ? 'text/csv; charset=UTF-8' : 'application/pdf'));
        header('Content-Disposition: attachment; filename="polystock-report.' . $format . '"');
        echo $document;
        exit;
    }

    $preview = $_SESSION['preview'] ?? null;
    if ($preview && $preview['expires'] < time()) {
        unset($_SESSION['preview']);
        $preview = null;
    }
    $context = [
        'user'=>$user, 'csrf'=>$_SESSION['csrf'], 'query'=>$_GET,
        'flash'=>$_SESSION['flash'] ?? null, 'preview'=>$path === '/imports' ? $preview : null,
    ];
    unset($_SESSION['flash']);
    session_write_close();
    [$status, $body] = renderPage($db, $pages[$path], $context);
    if ($status !== 200) {
        if ($status === 503) {
            header('Retry-After: 1');
        }
        failRequest($status, 'Page temporarily unavailable. Try again.');
    }
    header('Content-Type: text/html; charset=UTF-8');
    echo $body;
} catch (DomainException $error) {
    failRequest(422, $error->getMessage());
} catch (Throwable $error) {
    error_log('PolyStock request failed: ' . get_class($error) . ' (' . $error->getCode() . ')');
    failRequest(500, 'Something went wrong. Check the application logs or try again.');
}
