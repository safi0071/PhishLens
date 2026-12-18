/**
 * Development environment.
 *
 * The API base URL lives here and nowhere else. No component may hardcode it.
 * It points at the PHP tier; the research service is never called directly.
 */
export const environment = {
  production: false,
  apiBaseUrl: 'http://localhost:8080',
};
