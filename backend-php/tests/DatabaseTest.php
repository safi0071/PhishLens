<?php

declare(strict_types=1);

namespace PhishLens\Tests;

use PhishLens\Database;
use PHPUnit\Framework\TestCase;

final class DatabaseTest extends TestCase
{
    protected function setUp(): void
    {
        Database::reset();
        putenv('DB_PATH=:memory:');
    }

    public function testMigrationsCreateEveryTable(): void
    {
        $pdo  = Database::connection();
        $stmt = $pdo->query("SELECT name FROM sqlite_master WHERE type='table'");
        self::assertNotFalse($stmt);
        $tables = array_column($stmt->fetchAll(), 'name');

        foreach (['users', 'sessions', 'scans'] as $table) {
            self::assertContains($table, $tables);
        }
    }

    public function testMigrationIsIdempotent(): void
    {
        $pdo = Database::connection();
        Database::migrate($pdo);
        Database::migrate($pdo);
        $stmt = $pdo->query('SELECT COUNT(*) c FROM users');
        self::assertNotFalse($stmt);
        /** @var array{c:int} $row */
        $row = $stmt->fetch();
        self::assertSame(0, (int) $row['c']);
    }
}
