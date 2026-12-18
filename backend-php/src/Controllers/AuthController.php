<?php

declare(strict_types=1);

namespace PhishLens\Controllers;

use PhishLens\Http;
use PhishLens\Services\SessionManager;

final class AuthController
{
    public function register(): never
    {
        $body     = Http::jsonBody();
        $email    = \is_string($body['email'] ?? null) ? trim($body['email']) : '';
        $password = \is_string($body['password'] ?? null) ? $body['password'] : '';

        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
            Http::error('a valid email is required', 422);
        }
        if (\strlen($password) < 8) {
            Http::error('password must be at least 8 characters', 422);
        }

        $user = SessionManager::register($email, $password);
        if ($user === null) {
            Http::error('that email is already registered', 409);
        }

        Http::json([
            'user'  => $user,
            'token' => SessionManager::issue($user['id']),
        ], 201);
    }

    public function login(): never
    {
        $body     = Http::jsonBody();
        $email    = \is_string($body['email'] ?? null) ? trim($body['email']) : '';
        $password = \is_string($body['password'] ?? null) ? $body['password'] : '';

        $user = SessionManager::verify($email, $password);
        if ($user === null) {
            Http::error('invalid credentials', 401);
        }

        Http::json([
            'user'  => $user,
            'token' => SessionManager::issue($user['id']),
        ]);
    }

    public function me(): never
    {
        $user = SessionManager::resolve(Http::bearerToken());
        if ($user === null) {
            Http::error('unauthenticated', 401);
        }

        Http::json(['user' => $user]);
    }

    public function logout(): never
    {
        $token = Http::bearerToken();
        if ($token !== null) {
            SessionManager::revoke($token);
        }

        Http::json(['ok' => true]);
    }
}
