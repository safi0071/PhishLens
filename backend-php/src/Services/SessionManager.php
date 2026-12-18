<?php

declare(strict_types=1);

namespace PhishLens\Services;

use PDO;
use PhishLens\Database;

final class SessionManager
{
    private const TTL_HOURS = 12;

    /** @return array{id:int,email:string}|null */
    public static function register(string $email, string $password): ?array
    {
        $pdo = Database::connection();

        $stmt = $pdo->prepare('SELECT id FROM users WHERE email = ?');
        $stmt->execute([$email]);
        if ($stmt->fetch() !== false) {
            return null;                       // already registered
        }

        $hash = password_hash($password, PASSWORD_DEFAULT);
        $pdo->prepare('INSERT INTO users (email, password_hash) VALUES (?, ?)')
            ->execute([$email, $hash]);

        return ['id' => (int) $pdo->lastInsertId(), 'email' => $email];
    }

    /** @return array{id:int,email:string}|null */
    public static function verify(string $email, string $password): ?array
    {
        $stmt = Database::connection()->prepare(
            'SELECT id, email, password_hash FROM users WHERE email = ?'
        );
        $stmt->execute([$email]);
        /** @var array{id:int,email:string,password_hash:string}|false $row */
        $row = $stmt->fetch();

        if ($row === false || !password_verify($password, $row['password_hash'])) {
            return null;
        }

        return ['id' => (int) $row['id'], 'email' => (string) $row['email']];
    }

    public static function issue(int $userId): string
    {
        $token   = bin2hex(random_bytes(32));
        $expires = (new \DateTimeImmutable('+' . self::TTL_HOURS . ' hours'))
            ->format('Y-m-d H:i:s');

        Database::connection()
            ->prepare('INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)')
            ->execute([$token, $userId, $expires]);

        return $token;
    }

    /** @return array{id:int,email:string}|null */
    public static function resolve(?string $token): ?array
    {
        if ($token === null || $token === '') {
            return null;
        }

        $stmt = Database::connection()->prepare(<<<'SQL'
            SELECT u.id, u.email
              FROM sessions s
              JOIN users u ON u.id = s.user_id
             WHERE s.token = ? AND s.expires_at > datetime('now')
        SQL);
        $stmt->execute([$token]);
        /** @var array{id:int,email:string}|false $row */
        $row = $stmt->fetch();

        return $row === false
            ? null
            : ['id' => (int) $row['id'], 'email' => (string) $row['email']];
    }

    public static function revoke(string $token): void
    {
        Database::connection()
            ->prepare('DELETE FROM sessions WHERE token = ?')
            ->execute([$token]);
    }
}
