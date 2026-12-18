<?php

declare(strict_types=1);

namespace PhishLens\Tests;

use PhishLens\Database;
use PhishLens\Services\SessionManager;
use PHPUnit\Framework\TestCase;

final class SessionManagerTest extends TestCase
{
    protected function setUp(): void
    {
        Database::reset();
        putenv('DB_PATH=:memory:');
        Database::connection();
    }

    public function testRegisterReturnsUser(): void
    {
        $user = SessionManager::register('a@example.com', 'correct-horse');
        self::assertNotNull($user);
        self::assertSame('a@example.com', $user['email']);
        self::assertGreaterThan(0, $user['id']);
    }

    public function testDuplicateRegistrationIsRejected(): void
    {
        SessionManager::register('a@example.com', 'correct-horse');
        self::assertNull(SessionManager::register('a@example.com', 'another-one'));
    }

    public function testPasswordIsHashedNotStored(): void
    {
        SessionManager::register('a@example.com', 'correct-horse');
        $stmt = Database::connection()->query('SELECT password_hash FROM users');
        self::assertNotFalse($stmt);
        /** @var array{password_hash:string} $row */
        $row = $stmt->fetch();
        self::assertNotSame('correct-horse', $row['password_hash']);
        self::assertTrue(password_verify('correct-horse', $row['password_hash']));
    }

    public function testVerifyAcceptsCorrectPasswordOnly(): void
    {
        SessionManager::register('a@example.com', 'correct-horse');
        self::assertNotNull(SessionManager::verify('a@example.com', 'correct-horse'));
        self::assertNull(SessionManager::verify('a@example.com', 'wrong'));
        self::assertNull(SessionManager::verify('nobody@example.com', 'correct-horse'));
    }

    public function testIssuedTokenResolvesToItsUser(): void
    {
        $user  = SessionManager::register('a@example.com', 'correct-horse');
        self::assertNotNull($user);
        $token = SessionManager::issue($user['id']);
        self::assertSame(64, \strlen($token));

        $resolved = SessionManager::resolve($token);
        self::assertNotNull($resolved);
        self::assertSame($user['id'], $resolved['id']);
    }

    public function testRevokedTokenNoLongerResolves(): void
    {
        $user = SessionManager::register('a@example.com', 'correct-horse');
        self::assertNotNull($user);
        $token = SessionManager::issue($user['id']);
        SessionManager::revoke($token);
        self::assertNull(SessionManager::resolve($token));
    }

    public function testUnknownAndEmptyTokensDoNotResolve(): void
    {
        self::assertNull(SessionManager::resolve(null));
        self::assertNull(SessionManager::resolve(''));
        self::assertNull(SessionManager::resolve(str_repeat('f', 64)));
    }

    public function testExpiredTokenDoesNotResolve(): void
    {
        $user = SessionManager::register('a@example.com', 'correct-horse');
        self::assertNotNull($user);
        $token = SessionManager::issue($user['id']);
        Database::connection()
            ->prepare("UPDATE sessions SET expires_at = datetime('now','-1 hour') WHERE token = ?")
            ->execute([$token]);
        self::assertNull(SessionManager::resolve($token));
    }
}
