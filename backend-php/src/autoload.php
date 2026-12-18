<?php

declare(strict_types=1);

/**
 * PSR-4 autoloader used when Composer's vendor/ is absent, so the service boots
 * in a bare container or before `composer install`. Composer's autoloader is
 * preferred when present.
 */
spl_autoload_register(static function (string $class): void {
    $prefix = 'PhishLens\\';
    if (!str_starts_with($class, $prefix)) {
        return;
    }
    $relative = substr($class, \strlen($prefix));
    $file = __DIR__ . '/' . str_replace('\\', '/', $relative) . '.php';
    if (is_file($file)) {
        require $file;
    }
});
