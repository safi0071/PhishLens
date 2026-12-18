<?php

declare(strict_types=1);

namespace PhishLens\Tests;

use PhishLens\Router;
use PHPUnit\Framework\TestCase;

final class RouterTest extends TestCase
{
    public function testEveryRequiredRouteIsRegistered(): void
    {
        $patterns = array_column((new Router())->table(), 'pattern');

        foreach ([
            '#^/api/health$#', '#^/api/auth/register$#', '#^/api/auth/login$#',
            '#^/api/auth/me$#', '#^/api/auth/logout$#', '#^/api/scan$#',
            '#^/api/scans$#', '#^/api/scans/(\d+)$#', '#^/api/stats$#',
        ] as $expected) {
            self::assertContains($expected, $patterns, "missing route {$expected}");
        }
    }

    public function testScanCreationIsPostOnly(): void
    {
        $routes = (new Router())->table();
        foreach ($routes as $route) {
            if ($route['pattern'] === '#^/api/scan$#') {
                self::assertSame('POST', $route['method']);
                return;
            }
        }
        self::fail('scan route not found');
    }
}
