<?php

declare(strict_types=1);

$composer = __DIR__ . '/../vendor/autoload.php';
require is_file($composer) ? $composer : __DIR__ . '/../src/autoload.php';

use PhishLens\Env;
use PhishLens\Http;
use PhishLens\Middleware\Cors;
use PhishLens\Router;

Env::load(__DIR__ . '/../.env');
Cors::apply();

set_exception_handler(static function (\Throwable $e): void {
    error_log('[phishlens] ' . $e->getMessage());
    $debug = (getenv('APP_DEBUG') ?: 'false') === 'true';
    Http::json(
        ['error' => 'internal error'] + ($debug ? ['detail' => $e->getMessage()] : []),
        500
    );
});

(new Router())->dispatch(
    (string) ($_SERVER['REQUEST_METHOD'] ?? 'GET'),
    (string) ($_SERVER['REQUEST_URI'] ?? '/')
);
