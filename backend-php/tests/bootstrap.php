<?php
declare(strict_types=1);
putenv('DB_PATH=:memory:');
putenv('ML_SERVICE_URL=http://ml-service.invalid:5000');
putenv('ALLOWED_ORIGIN=http://localhost:4200');
$composer = __DIR__ . '/../vendor/autoload.php';
require is_file($composer) ? $composer : __DIR__ . '/../src/autoload.php';
