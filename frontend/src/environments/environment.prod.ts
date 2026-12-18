/**
 * Production environment.
 *
 * frontend/Dockerfile rewrites apiBaseUrl from the API_BASE_URL build argument
 * (see .env.example), so keep the value single-quoted on one line. An empty
 * string makes the frontend call its own origin, which is correct only when a
 * reverse proxy fronts both tiers.
 */
export const environment = {
  production: true,
  apiBaseUrl: 'http://localhost:8080',
};
