import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { environment } from '../../environments/environment';
import { authInterceptor, isApiRequest } from './auth.interceptor';
import { AuthService, TOKEN_KEY } from './auth.service';

const BASE = environment.apiBaseUrl;

describe('authInterceptor', () => {
  let http: HttpClient;
  let ctl: HttpTestingController;

  function setup(token: string | null): void {
    localStorage.clear();
    if (token) localStorage.setItem(TOKEN_KEY, token);
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpClient);
    ctl = TestBed.inject(HttpTestingController);
  }

  afterEach(() => {
    ctl.verify();
    localStorage.clear();
  });

  it('attaches Authorization: Bearer <token> to /api calls', () => {
    setup('tok-9');
    http.get(`${BASE}/api/scans`).subscribe();
    const req = ctl.expectOne(`${BASE}/api/scans`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer tok-9');
    req.flush({});
  });

  it('never sends the token to another origin', () => {
    setup('tok-9');
    http.get('https://elsewhere.example/api/scans').subscribe();
    const req = ctl.expectOne('https://elsewhere.example/api/scans');
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({});
  });

  it('sends no header when signed out', () => {
    setup(null);
    http.post(`${BASE}/api/auth/login`, {}).subscribe();
    const req = ctl.expectOne(`${BASE}/api/auth/login`);
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({});
  });

  it('clears the session and goes to /login on a 401 from an authenticated call', () => {
    setup('expired');
    const router = TestBed.inject(Router);
    const nav = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    http.get(`${BASE}/api/scans`).subscribe({ error: () => undefined });
    ctl.expectOne(`${BASE}/api/scans`).flush({}, { status: 401, statusText: 'Unauthorized' });
    expect(TestBed.inject(AuthService).isAuthenticated()).toBe(false);
    expect(nav).toHaveBeenCalledWith(['/login'], { queryParams: { expired: 1 } });
  });

  it('does not treat a failed login (401) as an expired session', () => {
    setup(null);
    const nav = vi.spyOn(TestBed.inject(Router), 'navigate');
    http.post(`${BASE}/api/auth/login`, {}).subscribe({ error: () => undefined });
    ctl.expectOne(`${BASE}/api/auth/login`).flush({}, { status: 401, statusText: 'Unauthorized' });
    expect(nav).not.toHaveBeenCalled();
  });

  it('isApiRequest matches only the configured base', () => {
    expect(isApiRequest('http://h:8080/api/scan', 'http://h:8080')).toBe(true);
    expect(isApiRequest('http://h:8080/apix', 'http://h:8080')).toBe(false);
    expect(isApiRequest('http://h:8080.evil/api/scan', 'http://h:8080')).toBe(false);
    expect(isApiRequest('/api/scan', '')).toBe(true);
  });
});
