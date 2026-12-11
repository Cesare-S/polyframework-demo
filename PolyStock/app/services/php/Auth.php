<?php
declare(strict_types=1);

namespace PolyStock;

use DomainException;

final class Auth
{
    public function __construct(private Db $db) {}

    public static function session(): void
    {
        session_save_path(dirname(__DIR__, 3) . '/storage/sessions');
        session_name('polystock_session');
        session_start([
            'use_strict_mode'=>1,
            'use_only_cookies'=>1,
            'cookie_httponly'=>1,
            'cookie_secure'=>(int)(getenv('COOKIE_SECURE') === '1'),
            'cookie_samesite'=>'Lax',
            'cookie_path'=>'/',
            'gc_maxlifetime'=>28800,
            'cache_limiter'=>'',
        ]);
        if (isset($_SESSION['last_seen']) && time() - $_SESSION['last_seen'] > 7200) {
            self::rotate();
        }
        $_SESSION['last_seen'] = time();
        $_SESSION['csrf'] ??= bin2hex(random_bytes(32));
    }

    public static function rotate(): void
    {
        $_SESSION = [];
        session_regenerate_id(true);
    }

    public function signIn(array $input, string $remote, bool $register): array
    {
        $bucket = hash('sha256', $remote . ($register ? ':register' : ':login'));
        $this->db->run("DELETE FROM auth_attempts WHERE window_start < now()-interval '1 day'");
        $attempts = $this->db->one(
            "INSERT INTO auth_attempts VALUES (?,now(),1)
             ON CONFLICT (bucket) DO UPDATE SET
               attempts=CASE WHEN auth_attempts.window_start<now()-interval '5 minutes' THEN 1 ELSE least(auth_attempts.attempts+1,1000) END,
               window_start=CASE WHEN auth_attempts.window_start<now()-interval '5 minutes' THEN now() ELSE auth_attempts.window_start END
             RETURNING attempts", [$bucket]
        )['attempts'];
        if ($attempts > ($register ? 8 : 15)) {
            throw new DomainException('Too many attempts. Try again in five minutes.');
        }
        $email = strtolower(Input::text($input['email'] ?? null, 'email', 254));
        $password = $input['password'] ?? null;
        if (!filter_var($email, FILTER_VALIDATE_EMAIL) || !is_string($password) || strlen($password) < 12 || strlen($password) > 72 || str_contains($password, "\0")) {
            throw new DomainException('Enter a valid email and a password of 12 to 72 bytes.');
        }
        if ($register) {
            $code = getenv('REGISTRATION_CODE') ?: '';
            if (strlen($code) < 16 || !is_string($input['code'] ?? null) || !hash_equals($code, $input['code'])) {
                throw new DomainException('Enter a valid workspace registration code.');
            }
            $name = Input::text($input['name'] ?? null, 'name', 100);
            $user = $this->db->one(
                'INSERT INTO users(name,email,password_hash) VALUES (?,?,?) ON CONFLICT (email) DO NOTHING RETURNING id,name',
                [$name, $email, password_hash($password, PASSWORD_DEFAULT)]
            );
            if (!$user) {
                throw new DomainException('An account already uses this email.');
            }
        } else {
            $user = $this->db->one('SELECT id,name,password_hash FROM users WHERE email=?', [$email]);
            $dummy = '$2y$12$X3uRVNzB7rAsJ6tdwj0lNeqp2w5RQ6z4owQxzEWYLS.5zNJy/xDYS';
            if (!password_verify($password, $user['password_hash'] ?? $dummy) || !$user) {
                throw new DomainException('Email or password is incorrect.');
            }
            if (password_needs_rehash($user['password_hash'], PASSWORD_DEFAULT)) {
                $this->db->run('UPDATE users SET password_hash=? WHERE id=? AND password_hash=?', [password_hash($password, PASSWORD_DEFAULT),$user['id'],$user['password_hash']]);
            }
        }
        return ['id'=>$user['id'], 'name'=>$user['name']];
    }
}
