<?php

declare(strict_types=1);

namespace PhishLens\Tests;

use PhishLens\Services\MlClient;
use PHPUnit\Framework\TestCase;

/** Exercises the orchestration contract without requiring the live service. */
final class MlClientTest extends TestCase
{
    public function testUnreachableServiceDegradesRatherThanThrowing(): void
    {
        $client = new MlClient('http://ml-service.invalid:5999', 1);
        $result = $client->predict('https://www.example.com');

        self::assertFalse($result['ok']);
        self::assertSame(503, $result['status']);
        self::assertArrayHasKey('error', $result);
    }

    public function testHealthReportsUnreachableService(): void
    {
        $client = new MlClient('http://ml-service.invalid:5999', 1);
        self::assertFalse($client->health()['ok']);
    }

    public function testSuccessfulResponseIsDecoded(): void
    {
        $client = new class ('http://stub', 1) extends MlClient {
            /**
             * @param array<string,mixed>|null $payload
             * @return array{ok:bool,status:int,data:array<string,mixed>,error?:string}
             */
            protected function send(string $method, string $path, ?array $payload): array
            {
                return ['ok' => true, 'status' => 200, 'data' => [
                    'result' => 'warning', 'confidence' => 'none',
                    'url' => $payload['url'] ?? '',
                ]];
            }
        };

        $result = $client->predict('https://www.paypal.com/signin');
        self::assertTrue($result['ok']);
        self::assertSame('warning', $result['data']['result']);
    }
}
