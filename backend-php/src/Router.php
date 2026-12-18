<?php

declare(strict_types=1);

namespace PhishLens;

use PhishLens\Controllers\AuthController;
use PhishLens\Controllers\CatalogController;
use PhishLens\Controllers\HealthController;
use PhishLens\Controllers\ScanController;

final class Router
{
    /** @var list<array{0:string,1:string,2:callable}> */
    private array $routes = [];

    public function __construct()
    {
        $auth    = new AuthController();
        $scan    = new ScanController();
        $catalog = new CatalogController();
        $health  = new HealthController();

        $this->add('GET',  '#^/$#',                  fn () => $health->index_root());
        $this->add('GET',  '#^/api/health$#',        fn () => $health->index());
        $this->add('POST', '#^/api/auth/register$#', fn () => $auth->register());
        $this->add('POST', '#^/api/auth/login$#',    fn () => $auth->login());
        $this->add('GET',  '#^/api/auth/me$#',       fn () => $auth->me());
        $this->add('POST', '#^/api/auth/logout$#',   fn () => $auth->logout());
        $this->add('POST', '#^/api/scan$#',          fn () => $scan->create());
        $this->add('GET',  '#^/api/scans$#',         fn () => $catalog->index());
        $this->add('GET',  '#^/api/scans/(\d+)$#',   fn (string $id) => $catalog->show((int) $id));
        $this->add('GET',  '#^/api/stats$#',         fn () => $catalog->stats());
    }

    private function add(string $method, string $pattern, callable $handler): void
    {
        $this->routes[] = [$method, $pattern, $handler];
    }

    /** @return list<array{method:string,pattern:string}> */
    public function table(): array
    {
        return array_map(
            static fn (array $r): array => ['method' => $r[0], 'pattern' => $r[1]],
            $this->routes
        );
    }

    public function dispatch(string $method, string $uri): never
    {
        $path = parse_url($uri, PHP_URL_PATH);
        $path = \is_string($path) ? rtrim($path, '/') : '/';
        if ($path === '') {
            $path = '/';
        }

        foreach ($this->routes as [$routeMethod, $pattern, $handler]) {
            if (preg_match($pattern, $path, $m) === 1) {
                if ($routeMethod !== $method) {
                    Http::error('method not allowed', 405);
                }
                array_shift($m);
                $handler(...$m);
            }
        }

        Http::error('not found: ' . $path, 404);
    }
}
