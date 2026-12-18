import { HttpErrorResponse } from '@angular/common/http';
import { environment } from '../../environments/environment';

/** A readable message from a PHP-tier error, which carries `{error: string}`. */
export function apiErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof HttpErrorResponse) {
    if (err.status === 0) {
      return `Cannot reach the PhishLens API at ${environment.apiBaseUrl || 'this origin'}.`;
    }
    const body: unknown = err.error;
    if (body && typeof body === 'object' && 'error' in body && typeof body.error === 'string') {
      return body.error;
    }
  }
  return fallback;
}
