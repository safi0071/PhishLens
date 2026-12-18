import { Routes } from '@angular/router';
import { authGuard, guestGuard } from './core/auth.guard';
import { AuthPageComponent } from './pages/auth-page';
import { HistoryPageComponent } from './pages/history-page';
import { ScanPageComponent } from './pages/scan-page';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'scan' },
  {
    path: 'login',
    component: AuthPageComponent,
    canActivate: [guestGuard],
    data: { mode: 'login' },
    title: 'Sign in · PhishLens',
  },
  {
    path: 'register',
    component: AuthPageComponent,
    canActivate: [guestGuard],
    data: { mode: 'register' },
    title: 'Create account · PhishLens',
  },
  {
    path: 'scan',
    component: ScanPageComponent,
    canActivate: [authGuard],
    title: 'Scan · PhishLens',
  },
  {
    path: 'history',
    component: HistoryPageComponent,
    canActivate: [authGuard],
    title: 'History · PhishLens',
  },
  { path: '**', redirectTo: 'scan' },
];
