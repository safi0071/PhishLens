import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { environment } from '../../environments/environment';
import { AuthService, TOKEN_KEY, USER_KEY } from './auth.service';

const API = `${environment.apiBaseUrl}/api/auth`;
const USER = { id: 7, email: 'a@b.test' };

describe('AuthService', () => {
  let http: HttpTestingController;

  function setup(): AuthService {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    return TestBed.inject(AuthService);
  }

  beforeEach(() => localStorage.clear());
  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('starts signed out with no stored token', () => {
    const auth = setup();
    expect(auth.isAuthenticated()).toBe(false);
    expect(auth.token()).toBeNull();
    expect(auth.user()).toBeNull();
  });

  it('login posts {email,password} and stores the bearer token and user', () => {
    const auth = setup();
    let returned: unknown;
    auth.login('a@b.test', 'secret-123').subscribe((u) => (returned = u));

    const req = http.expectOne(`${API}/login`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ email: 'a@b.test', password: 'secret-123' });
    req.flush({ user: USER, token: 'tok-1' });

    expect(returned).toEqual(USER);
    expect(auth.token()).toBe('tok-1');
    expect(auth.isAuthenticated()).toBe(true);
    expect(auth.user()).toEqual(USER);
    expect(localStorage.getItem(TOKEN_KEY)).toBe('tok-1');
    expect(JSON.parse(localStorage.getItem(USER_KEY) ?? 'null')).toEqual(USER);
  });

  it('register posts to /register and stores the token', () => {
    const auth = setup();
    auth.register('a@b.test', 'secret-123').subscribe();
    const req = http.expectOne(`${API}/register`);
    expect(req.request.body).toEqual({ email: 'a@b.test', password: 'secret-123' });
    req.flush({ user: USER, token: 'tok-2' }, { status: 201, statusText: 'Created' });
    expect(auth.token()).toBe('tok-2');
  });

  it('does not store anything when login fails', () => {
    const auth = setup();
    let failed = false;
    auth.login('a@b.test', 'wrong').subscribe({ error: () => (failed = true) });
    http
      .expectOne(`${API}/login`)
      .flush({ error: 'invalid credentials' }, { status: 401, statusText: 'Unauthorized' });
    expect(failed).toBe(true);
    expect(auth.isAuthenticated()).toBe(false);
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it('restores a session from storage', () => {
    localStorage.setItem(TOKEN_KEY, 'persisted');
    localStorage.setItem(USER_KEY, JSON.stringify(USER));
    const auth = setup();
    expect(auth.isAuthenticated()).toBe(true);
    expect(auth.token()).toBe('persisted');
    expect(auth.user()).toEqual(USER);
  });

  it('logout revokes server-side and clears local state', () => {
    localStorage.setItem(TOKEN_KEY, 'persisted');
    const auth = setup();
    auth.logout().subscribe();
    const req = http.expectOne(`${API}/logout`);
    expect(req.request.method).toBe('POST');
    req.flush({ ok: true });
    expect(auth.isAuthenticated()).toBe(false);
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it('logout clears local state even when the server call fails', () => {
    localStorage.setItem(TOKEN_KEY, 'persisted');
    const auth = setup();
    auth.logout().subscribe({ error: () => undefined });
    http.expectOne(`${API}/logout`).flush(null, { status: 500, statusText: 'Server Error' });
    expect(auth.isAuthenticated()).toBe(false);
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it('logout without a token makes no request', () => {
    const auth = setup();
    auth.logout().subscribe();
    http.expectNone(`${API}/logout`);
  });

  it('me() refreshes the stored user', () => {
    localStorage.setItem(TOKEN_KEY, 'persisted');
    const auth = setup();
    auth.me().subscribe();
    http.expectOne(`${API}/me`).flush({ user: USER });
    expect(auth.user()).toEqual(USER);
  });
});
