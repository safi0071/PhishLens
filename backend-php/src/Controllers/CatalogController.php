<?php

declare(strict_types=1);

namespace PhishLens\Controllers;

use PhishLens\Database;
use PhishLens\Http;
use PhishLens\Services\SessionManager;

/** Record/catalogue management over the authenticated user's scan history. */
final class CatalogController
{
    public function index(): never
    {
        $user = SessionManager::resolve(Http::bearerToken());
        if ($user === null) {
            Http::error('unauthenticated', 401);
        }

        $limit  = (int) ($_GET['limit'] ?? 50);
        $limit  = max(1, min($limit, 200));
        $offset = max(0, (int) ($_GET['offset'] ?? 0));

        $stmt = Database::connection()->prepare(<<<'SQL'
            SELECT id, url, result, confidence, phishing_probability,
                   model_used, extraction_status, created_at
              FROM scans
             WHERE user_id = ?
             ORDER BY id DESC
             LIMIT ? OFFSET ?
        SQL);
        $stmt->execute([$user['id'], $limit, $offset]);

        $count = Database::connection()->prepare('SELECT COUNT(*) c FROM scans WHERE user_id = ?');
        $count->execute([$user['id']]);
        /** @var array{c:int}|false $total */
        $total = $count->fetch();

        Http::json([
            'total'  => $total === false ? 0 : (int) $total['c'],
            'limit'  => $limit,
            'offset' => $offset,
            'items'  => $stmt->fetchAll(),
        ]);
    }

    public function show(int $id): never
    {
        $user = SessionManager::resolve(Http::bearerToken());
        if ($user === null) {
            Http::error('unauthenticated', 401);
        }

        $stmt = Database::connection()->prepare(
            'SELECT * FROM scans WHERE id = ? AND user_id = ?'
        );
        $stmt->execute([$id, $user['id']]);
        /** @var array<string,mixed>|false $row */
        $row = $stmt->fetch();

        if ($row === false) {
            Http::error('scan not found', 404);
        }

        $decoded = json_decode((string) ($row['raw_response'] ?? '{}'), true);
        $row['raw_response'] = \is_array($decoded) ? $decoded : [];

        Http::json(['scan' => $row]);
    }

    public function stats(): never
    {
        $user = SessionManager::resolve(Http::bearerToken());
        if ($user === null) {
            Http::error('unauthenticated', 401);
        }

        $stmt = Database::connection()->prepare(<<<'SQL'
            SELECT result, COUNT(*) AS n
              FROM scans WHERE user_id = ?
             GROUP BY result
        SQL);
        $stmt->execute([$user['id']]);

        $byResult = [];
        /** @var array{result:string,n:int} $row */
        foreach ($stmt->fetchAll() as $row) {
            $byResult[(string) $row['result']] = (int) $row['n'];
        }

        Http::json(['by_result' => $byResult, 'total' => array_sum($byResult)]);
    }
}
