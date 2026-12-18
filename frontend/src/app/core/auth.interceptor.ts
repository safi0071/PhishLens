import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';

/** Endpoints where a 401 means "wrong credentials", not "session expired". */
const CREDENTIAL_ENDPOINTS = ['/api/auth/login', '/api/auth/register'];

/** True only for calls to the PHP tier's /api: the token never leaves for another origin. */
export function isApiRequest(url: string, base: string = environment.apiBaseUrl): boolean {
  const prefix = `${base}/api`;
  return url === prefix || url.startsWith(`${prefix}/`);
}

/**
 * Attaches `Authorization: Bearer <token>` to every /api call. On a 401 from
 * an authenticated endpoint the session is dead (expired or revoked), so it is
 * cleared and the user sent to sign in again.
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  if (!isApiRequest(req.url)) {
    return next(req);
  }

  const auth = inject(AuthService);
  const router = inject(Router);
  const token = auth.token();
  const outgoing = token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;

  return next(outgoing).pipe(
    catchError((err: unknown) => {
      const credentialCall = CREDENTIAL_ENDPOINTS.some((p) => req.url.endsWith(p));
      if (err instanceof HttpErrorResponse && err.status === 401 && !credentialCall) {
        auth.clear();
        void router.navigate(['/login'], { queryParams: { expired: 1 } });
      }
      return throwError(() => err);
    }),
  );
};
