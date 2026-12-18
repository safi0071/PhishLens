<?php

declare(strict_types=1);

namespace PhishLens;

use PDO;

/**
 * SQLite persistence for users, sessions and scan records.
 *
 * SQLite is used deliberately: the catalogue is small, and a file-backed store
 * keeps the Compose stack to three services without a database container to
 * fail independently. Swap the DSN for MySQL without touching callers.
 */
final class Database
{
    private static ?PDO $pdo = null;

    public static function connection(): PDO
    {
        if (self::$pdo instanceof PDO) {
            return self::$pdo;
        }

        $path = getenv('DB_PATH') ?: __DIR__ . '/../storage/phishlens.sqlite';
        if ($path !== ':memory:') {
            $dir = \dirname($path);
            if (!is_dir($dir)) {
                mkdir($dir, 0o775, true);
            }
        }

        $pdo = new PDO('sqlite:' . $path);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $pdo->setAttribute(PDO::ATTR_DEFAULT_FETCH_MODE, PDO::FETCH_ASSOC);
        $pdo->exec('PRAGMA foreign_keys = ON');

        self::$pdo = $pdo;
        self::migrate($pdo);

        return $pdo;
    }

    /** Reset the shared handle. Used by the test suite. */
    public static function reset(): void
    {
        self::$pdo = null;
    }

    public static function migrate(PDO $pdo): void
    {
        $pdo->exec(<<<'SQL'
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT (datetime('now'))
            )
        SQL);

        $pdo->exec(<<<'SQL'
            CREATE TABLE IF NOT EXISTS sessions (
                token      TEXT PRIMARY KEY,
                user_id    INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        SQL);

        $pdo->exec(<<<'SQL'
            CREATE TABLE IF NOT EXISTS scans (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id             INTEGER NOT NULL,
                url                 TEXT NOT NULL,
                result              TEXT NOT NULL,
                confidence          TEXT NOT NULL,
                phishing_probability REAL,
                model_used          TEXT NOT NULL,
                extraction_status   TEXT NOT NULL,
                explanation         TEXT,
                raw_response        TEXT NOT NULL,
                created_at          TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        SQL);

        $pdo->exec('CREATE INDEX IF NOT EXISTS idx_scans_user ON scans(user_id, id DESC)');
    }
}
