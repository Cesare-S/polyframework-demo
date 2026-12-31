<?php
declare(strict_types=1);
use PolyFramework\Response;

function db(): PDO {
    $db = new PDO('sqlite:storage/application.db', null, null, [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    $db->exec('PRAGMA busy_timeout=1000');
    return $db;
}
function sql(PDO $db, string $query, array $params=[]): PDOStatement {
    $s=$db->prepare($query); $s->execute($params); return $s;
}
function initDb(): void {
    $db=db();
    $db->exec('CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, owner TEXT NOT NULL, csrf TEXT NOT NULL, expires INTEGER NOT NULL)');
    $db->exec('CREATE TABLE IF NOT EXISTS operations (owner TEXT NOT NULL, ref TEXT NOT NULL, label TEXT NOT NULL, digest TEXT NOT NULL, qty INTEGER NOT NULL, job TEXT, created INTEGER NOT NULL, PRIMARY KEY(owner,ref))');
    $db->exec('CREATE TABLE IF NOT EXISTS inventory (id INTEGER PRIMARY KEY, remaining INTEGER NOT NULL CHECK(remaining>=0))');
    $db->exec('INSERT OR IGNORE INTO inventory VALUES(1,1000)');
}
function reply(array $data, int $status=200): Response {
    return Response::json($data,$status)->header('Cache-Control','no-store');
}
function problem(string $message,int $status): Response { return reply(['error'=>$message],$status); }
function cookieName(): string { return 'pf_' . getenv('APP_NAME'); }
function session($r): ?array {
    $token=$r->cookies->get(cookieName(),'');
    if (!preg_match('/^[a-f0-9]{64}$/D',$token)) return null;
    return sql(db(),'SELECT owner,csrf FROM sessions WHERE token=? AND expires>?',[hash('sha256',$token),time()])->fetch(PDO::FETCH_ASSOC) ?: null;
}
function login($r): Response {
    $a=(array)$r->json(); $user=$a['user']??null; $password=$a['password']??null;
    // Two synthetic accounts provisioned via environment for this local demo.
    if (!in_array($user,['alice','bob'],true) || !is_string($password) || !getenv('DEMO_PASSWORD') ||
        !hash_equals((string)getenv('DEMO_PASSWORD'),$password)) return problem('Invalid credentials',401);
    $token=bin2hex(random_bytes(32)); $csrf=bin2hex(random_bytes(32)); $db=db();
    sql($db,'DELETE FROM sessions WHERE expires<=?',[time()]);
    sql($db,'INSERT INTO sessions VALUES(?,?,?,?)',[hash('sha256',$token),$user,$csrf,time()+3600]);
    return reply(['owner'=>$user,'csrf'=>$csrf])->cookie(cookieName(),$token,maxAge:3600,sameSite:'Strict');
}
function protectedAction(callable $fn, bool $write=false): Closure {
    return static function($r) use($fn,$write): Response {
        $s=session($r);
        if (!$s) return problem('Sign in required',401);
        if ($write && !hash_equals($s['csrf'],$r->headers->get('X-CSRF-Token',''))) return problem('Invalid CSRF token',403);
        return $fn($r,$s);
    };
}
function logout($r,array $s): Response {
    sql(db(),'DELETE FROM sessions WHERE token=?',[hash('sha256',$r->cookies->get(cookieName()))]);
    return reply(['ok'=>true])->deleteCookie(cookieName());
}
