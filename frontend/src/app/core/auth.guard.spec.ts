import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import {
  ActivatedRouteSnapshot,
  Router,
  RouterStateSnapshot,
  UrlTree,
  provideRouter,
} from '@angular/router';
import { authGuard } from './auth.guard';
import { TOKEN_KEY } from './auth.service';

describe('authGuard', () => {
  function run(): boolean | UrlTree {
    TestBed.configureTestingModule({ providers: [provideRouter([]), provideHttpClient()] });
    return TestBed.runInInjectionContext(() =>
      authGuard({} as ActivatedRouteSnapshot, { url: '/history' } as RouterStateSnapshot),
    ) as boolean | UrlTree;
  }

  afterEach(() => localStorage.clear());

  it('redirects to /login when signed out', () => {
    localStorage.clear();
    const result = run();
    expect(result).toBeInstanceOf(UrlTree);
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe('/login?next=%2Fhistory');
  });

  it('allows the route with a session', () => {
    localStorage.setItem(TOKEN_KEY, 'tok');
    expect(run()).toBe(true);
  });
});
