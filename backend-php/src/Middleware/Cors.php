<?php

declare(strict_types=1);

namespace PhishLens\Middleware;

/**
 * CORS for the Angular tier. The allowed origin is configuration, never "*",
 * because the API issues and accepts bearer tokens.
 */
final class Cors
{
    public static function apply(): void
    {
        $allowed = getenv('ALLOWED_ORIGIN') ?: 'http://localhost:4200';
        $origin  = $_SERVER['HTTP_ORIGIN'] ?? '';

        $permitted = array_map('trim', explode(',', $allowed));
        if (\is_string($origin) && \in_array($origin, $permitted, true)) {
            header('Access-Control-Allow-Origin: ' . $origin);
            header('Vary: Origin');
        }

        header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
        header('Access-Control-Allow-Headers: Content-Type, Authorization');
        header('Access-Control-Max-Age: 86400');

        if (($_SERVER['REQUEST_METHOD'] ?? '') === 'OPTIONS') {
            http_response_code(204);
            exit;
        }
    }
}
