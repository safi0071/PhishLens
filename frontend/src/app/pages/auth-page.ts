import { Component, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { map } from 'rxjs';
import { apiErrorMessage } from '../core/api-error';
import { AuthService } from '../core/auth.service';
import { IconComponent } from '../shared/icon';

type Mode = 'login' | 'register';

/** Sign-in and registration share one form; the route's data picks the mode. */
@Component({
  selector: 'app-auth-page',
  imports: [ReactiveFormsModule, RouterLink, IconComponent],
  template: `
    <div class="auth-wrap">
      <section class="card auth-panel" aria-labelledby="auth-title">
        <div class="auth-intro">
          <span class="brand-mark"><app-icon name="shield" /></span>
          <h1 id="auth-title">
            {{ mode === 'login' ? 'Sign in to PhishLens' : 'Create your account' }}
          </h1>
          <p>
            {{
              mode === 'login'
                ? 'Scan URLs and review your scan history.'
                : 'An account keeps a private history of the URLs you scan.'
            }}
          </p>
        </div>

        @if (expired()) {
          <p class="notice" role="status">
            <app-icon name="info" /><span>Your session ended. Sign in again to continue.</span>
          </p>
        }

        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <div class="field">
            <label for="email">Email</label>
            <input
              id="email"
              type="email"
              formControlName="email"
              autocomplete="email"
              autocapitalize="off"
              spellcheck="false"
              [attr.aria-invalid]="showError('email') ? 'true' : null"
              [attr.aria-describedby]="showError('email') ? 'email-error' : null"
            />
            @if (showError('email')) {
              <p class="field-error" id="email-error">Enter a valid email address.</p>
            }
          </div>
          <div class="field">
            <label for="password">Password</label>
            <div class="input-group">
              <input
                id="password"
                [type]="reveal() ? 'text' : 'password'"
                formControlName="password"
                [attr.autocomplete]="mode === 'login' ? 'current-password' : 'new-password'"
                [attr.aria-invalid]="showError('password') ? 'true' : null"
                [attr.aria-describedby]="mode === 'register' ? 'password-hint' : null"
              />
              <button
                type="button"
                class="btn btn-ghost btn-sm reveal"
                [attr.aria-pressed]="reveal()"
                (click)="reveal.set(!reveal())"
              >
                {{ reveal() ? 'Hide' : 'Show' }}
                <span class="visually-hidden">password</span>
              </button>
            </div>
            @if (mode === 'register') {
              <p class="hint" id="password-hint">At least 8 characters.</p>
            }
          </div>

          <button type="submit" class="btn-block" [disabled]="busy()" [attr.aria-busy]="busy()">
            @if (busy()) {
              <span class="spinner" aria-hidden="true"></span> Please wait…
            } @else {
              {{ mode === 'login' ? 'Sign in' : 'Create account' }}
            }
          </button>
        </form>

        @if (error()) {
          <p class="error" role="alert">
            <app-icon name="info" /><span>{{ error() }}</span>
          </p>
        }

        <p class="auth-switch">
          @if (mode === 'login') {
            New to PhishLens? <a routerLink="/register">Create an account</a>
          } @else {
            Already have an account? <a routerLink="/login">Sign in</a>
          }
        </p>
      </section>
    </div>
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
  readonly reveal = signal(false);
  private readonly attempted = signal(false);

  readonly form = new FormGroup({
    email: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.email],
    }),
    password: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
  });

  /** Field errors appear after a submit attempt, not while the user is still typing. */
  showError(field: 'email' | 'password'): boolean {
    return this.attempted() && this.form.controls[field].invalid;
  }

  submit(): void {
    this.attempted.set(true);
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
