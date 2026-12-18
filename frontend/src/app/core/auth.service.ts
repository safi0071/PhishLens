import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, finalize, map, of, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { AuthResponse, User } from './api.types';

export const TOKEN_KEY = 'phishlens.token';
export const USER_KEY = 'phishlens.user';

/**
 * Holds the bearer token issued by the PHP tier. The token is persisted in
 * localStorage so a reload keeps the session; the PHP tier expires it after
 * 12 hours, and the interceptor clears it on the first 401.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiBaseUrl}/api/auth`;

  private readonly tokenSig = signal<string | null>(readStorage(TOKEN_KEY));
  private readonly userSig = signal<User | null>(parseUser(readStorage(USER_KEY)));

  readonly user = this.userSig.asReadonly();
  readonly isAuthenticated = computed(() => this.tokenSig() !== null);

  token(): string | null {
    return this.tokenSig();
  }

  register(email: string, password: string): Observable<User> {
    return this.http.post<AuthResponse>(`${this.base}/register`, { email, password }).pipe(
      tap((res) => this.store(res)),
      map((res) => res.user),
    );
  }

  login(email: string, password: string): Observable<User> {
    return this.http.post<AuthResponse>(`${this.base}/login`, { email, password }).pipe(
      tap((res) => this.store(res)),
      map((res) => res.user),
    );
  }

  /** Re-resolve the session against the server. */
  me(): Observable<User> {
    return this.http.get<{ user: User }>(`${this.base}/me`).pipe(
      map((res) => res.user),
      tap((user) => {
        this.userSig.set(user);
        writeStorage(USER_KEY, JSON.stringify(user));
      }),
    );
  }

  /** Revoke the token server-side, then forget it locally whatever the outcome. */
  logout(): Observable<void> {
    if (this.tokenSig() === null) {
      return of(undefined);
    }
    return this.http.post<{ ok: boolean }>(`${this.base}/logout`, {}).pipe(
      map(() => undefined),
      finalize(() => this.clear()),
    );
  }

  /** Forget the session locally without calling the server. */
  clear(): void {
    this.tokenSig.set(null);
    this.userSig.set(null);
    removeStorage(TOKEN_KEY);
    removeStorage(USER_KEY);
  }

  private store(res: AuthResponse): void {
    this.tokenSig.set(res.token);
    this.userSig.set(res.user);
    writeStorage(TOKEN_KEY, res.token);
    writeStorage(USER_KEY, JSON.stringify(res.user));
  }
}

function storage(): Storage | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage;
  } catch {
    return null;
  }
}

function readStorage(key: string): string | null {
  return storage()?.getItem(key) ?? null;
}

function writeStorage(key: string, value: string): void {
  storage()?.setItem(key, value);
}

function removeStorage(key: string): void {
  storage()?.removeItem(key);
}

function parseUser(raw: string | null): User | null {
  if (!raw) return null;
  try {
    const u: unknown = JSON.parse(raw);
    if (u && typeof u === 'object' && 'id' in u && 'email' in u) {
      return { id: Number(u.id), email: String(u.email) };
    }
  } catch {
    /* corrupt entry: treat as signed out of the profile, token still decides */
  }
  return null;
}
