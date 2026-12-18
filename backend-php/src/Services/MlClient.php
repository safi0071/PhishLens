<?php

declare(strict_types=1);

namespace PhishLens\Services;

/**
 * Client for the Python research microservice.
 *
 * The research service listens only on the internal Compose bridge network and
 * is never published to the host; all public traffic enters through this PHP
 * tier. That is what makes the orchestration boundary real rather than nominal.
 *
 * Implemented on ext-curl so the runtime image needs no Composer packages.
 */
class MlClient
{
    private string $base;
    private int $timeout;

    public function __construct(?string $baseUrl = null, ?int $timeout = null)
    {
        $env        = getenv('ML_SERVICE_URL');
        $this->base = rtrim($baseUrl ?? ($env === false ? 'http://ml-service:5000' : $env), '/');
        $envTimeout = getenv('ML_TIMEOUT');
        $this->timeout = $timeout ?? (int) ($envTimeout === false ? 10 : $envTimeout);
    }

    /** @return array{ok:bool,status:int,data:array<string,mixed>,error?:string} */
    public function predict(string $url): array
    {
        return $this->send('POST', '/predict', ['url' => $url]);
    }

    /** @return array{ok:bool,detail:string} */
    public function health(): array
    {
        $res = $this->send('GET', '/health', null);

        return $res['ok']
            ? ['ok' => true, 'detail' => 'reachable']
            : ['ok' => false, 'detail' => $res['error'] ?? ('status ' . $res['status'])];
    }

    /**
     * @param array<string,mixed>|null $payload
     * @return array{ok:bool,status:int,data:array<string,mixed>,error?:string}
     */
    protected function send(string $method, string $path, ?array $payload): array
    {
        $ch = curl_init($this->base . $path);
        if ($ch === false) {
            return ['ok' => false, 'status' => 0, 'data' => [], 'error' => 'curl init failed'];
        }

        curl_setopt_array($ch, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT        => $this->timeout,
            CURLOPT_CONNECTTIMEOUT => min(5, $this->timeout),
            CURLOPT_CUSTOMREQUEST  => $method,
        ]);

        if ($payload !== null) {
            curl_setopt($ch, CURLOPT_POSTFIELDS, (string) json_encode($payload));
            curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
        }

        $body   = curl_exec($ch);
        $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        $err    = curl_error($ch);
        curl_close($ch);

        if ($body === false || $err !== '') {
            return [
                'ok'     => false,
                'status' => 503,
                'data'   => [],
                'error'  => 'research service unreachable: ' . ($err !== '' ? $err : 'no response'),
            ];
        }

        $decoded = json_decode((string) $body, true);

        return [
            'ok'     => $status >= 200 && $status < 300,
            'status' => $status,
            'data'   => \is_array($decoded) ? $decoded : [],
        ];
    }
}
