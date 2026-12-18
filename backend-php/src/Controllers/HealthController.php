<?php

declare(strict_types=1);

namespace PhishLens\Controllers;

use PhishLens\Database;
use PhishLens\Http;
use PhishLens\Services\MlClient;

final class HealthController
{
    public function __construct(private readonly MlClient $ml = new MlClient()) {}

    public function index(): never
    {
        try {
            Database::connection()->query('SELECT 1');
            $db = true;
        } catch (\Throwable) {
            $db = false;
        }

        $research = $this->ml->health();
        $healthy  = $db && $research['ok'];

        Http::json([
            'service'  => 'phishlens-backend-php',
            'status'   => $healthy ? 'ok' : 'degraded',
            'database' => $db ? 'ok' : 'error',
            'research_service' => $research,
        ], $healthy ? 200 : 503);
    }

    public function index_root(): never
    {
        Http::json([
            'service' => 'phishlens-backend-php',
            'version' => getenv('APP_VERSION') ?: 'v1.0.0',
            'endpoints' => [
                'POST /api/auth/register', 'POST /api/auth/login',
                'GET /api/auth/me', 'POST /api/auth/logout',
                'POST /api/scan', 'GET /api/scans', 'GET /api/scans/{id}',
                'GET /api/stats', 'GET /api/health',
            ],
        ]);
    }
}
