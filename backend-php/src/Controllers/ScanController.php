<?php

declare(strict_types=1);

namespace PhishLens\Controllers;

use PhishLens\Database;
use PhishLens\Http;
use PhishLens\Services\MlClient;
use PhishLens\Services\SessionManager;

/**
 * Orchestration tier: authenticates the caller, forwards the URL to the Python
 * research service, persists the verdict as a catalogue record, and returns the
 * combined response. The frontend never speaks to the research service directly.
 */
final class ScanController
{
    public function __construct(private readonly MlClient $ml = new MlClient()) {}

    public function create(): never
    {
        $user = SessionManager::resolve(Http::bearerToken());
        if ($user === null) {
            Http::error('unauthenticated', 401);
        }

        $body = Http::jsonBody();
        $url  = \is_string($body['url'] ?? null) ? trim($body['url']) : '';

        if ($url === '') {
            Http::error("field 'url' is required", 422);
        }
        if (\strlen($url) > 2048) {
            Http::error('url too long', 422);
        }

        $prediction = $this->ml->predict($url);
        if (!$prediction['ok']) {
            Http::json([
                'error'  => $prediction['error'] ?? 'research service returned an error',
                'status' => $prediction['status'],
            ], 502);
        }

        $data = $prediction['data'];
        $id   = $this->persist($user['id'], $url, $data);

        Http::json(['id' => $id, 'scan' => $data], 201);
    }

    /** @param array<string,mixed> $data */
    private function persist(int $userId, string $url, array $data): int
    {
        $pdo  = Database::connection();
        $prob = $data['phishing_probability'] ?? null;

        $pdo->prepare(<<<'SQL'
            INSERT INTO scans
                (user_id, url, result, confidence, phishing_probability,
                 model_used, extraction_status, explanation, raw_response)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        SQL)->execute([
            $userId,
            $url,
            (string) ($data['result'] ?? 'unknown'),
            (string) ($data['confidence'] ?? 'unknown'),
            \is_numeric($prob) ? (float) $prob : null,
            (string) ($data['model_used'] ?? 'unknown'),
            (string) ($data['extraction_status'] ?? 'unknown'),
            (string) ($data['explanation'] ?? ''),
            (string) json_encode($data, JSON_UNESCAPED_SLASHES),
        ]);

        return (int) $pdo->lastInsertId();
    }
}
