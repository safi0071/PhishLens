import { Component, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { map } from 'rxjs';
import { apiErrorMessage } from '../core/api-error';
import { AuthService } from '../core/auth.service';

type Mode = 'login' | 'register';

/** Sign-in and registration share one form; the route's data picks the mode. */
@Component({
  selector: 'app-auth-page',
  imports: [ReactiveFormsModule, RouterLink],
  template: `
    <section class="panel auth-panel">
      <h2>{{ mode === 'login' ? 'Sign in' : 'Create an account' }}</h2>
      @if (expired()) {
        <p class="notice-inline">Your session ended. Sign in again to continue.</p>
      }
      <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
        <label for="email">Email</label>
        <input id="email" type="email" formControlName="email" autocomplete="email" />
        <label for="password">Password</label>
        <input
          id="password"
          type="password"
          formControlName="password"
          [attr.autocomplete]="mode === 'login' ? 'current-password' : 'new-password'"
        />
        @if (mode === 'register') {
          <p class="muted">At least 8 characters.</p>
        }
        <div class="actions">
          <button type="submit" [disabled]="busy()">
            {{ busy() ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Register' }}
          </button>
        </div>
      </form>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
      <p class="muted switch">
        @if (mode === 'login') {
          No account? <a routerLink="/register">Register</a>
        } @else {
          Already registered? <a routerLink="/login">Sign in</a>
        }
      </p>
    </section>
  `,
})
export class AuthPageComponent {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly mode: Mode = this.route.snapshot.data['mode'] === 'register' ? 'register' : 'login';
  readonly expired = toSignal(this.route.queryParamMap.pipe(map((q) => q.has('expired'))), {
    initialValue: false,
  });
  readonly busy = signal(false);
  readonly error = signal('');

  readonly form = new FormGroup({
    email: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.email],
    }),
    password: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
  });

  submit(): void {
    const { email, password } = this.form.getRawValue();
    if (this.form.invalid) {
      this.error.set('Enter a valid email address and a password.');
      return;
    }
    if (this.mode === 'register' && password.length < 8) {
      this.error.set('Password must be at least 8 characters.');
      return;
    }

    this.busy.set(true);
    this.error.set('');
    const call =
      this.mode === 'login'
        ? this.auth.login(email.trim(), password)
        : this.auth.register(email.trim(), password);

    call.subscribe({
      next: () => {
        const next = this.route.snapshot.queryParamMap.get('next');
        void this.router.navigateByUrl(next && next.startsWith('/') ? next : '/scan');
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Request failed.'));
        this.busy.set(false);
      },
    });
  }
}
