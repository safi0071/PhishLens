import { Component, computed, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ScanResult } from '../core/api.types';
import { apiErrorMessage } from '../core/api-error';
import { ScanService } from '../core/scan.service';
import { IconComponent } from '../shared/icon';
import { ScanResultComponent } from '../shared/scan-result';

/** One URL of each shape, so a first-time user can see all three outcomes. */
const EXAMPLES = ['https://www.google.com', 'https://www.paypal.com/signin', 'www.example.com'];

/** Posts `{url}` to /api/scan and renders `response.scan`. */
@Component({
  selector: 'app-scan-page',
  imports: [ReactiveFormsModule, ScanResultComponent, IconComponent],
  template: `
    <div class="page-head">
      <h1>Scan a URL</h1>
      <p>
        Check whether a web address looks like phishing. PhishLens reads the text of the URL; it
        never opens the page.
      </p>
    </div>

    <section class="card" aria-label="Scan form">
      <form class="scan-form" [formGroup]="form" (ngSubmit)="submit()" novalidate>
        <label for="url">URL to check</label>
        <div class="url-row">
          <input
            id="url"
            type="text"
            inputmode="url"
            formControlName="url"
            placeholder="https://www.example.com"
            autocomplete="off"
            autocapitalize="off"
            spellcheck="false"
            [attr.aria-describedby]="error() ? 'url-hint url-error' : 'url-hint'"
            [attr.aria-invalid]="invalid() ? 'true' : null"
          />
          <button type="submit" [disabled]="busy()" [attr.aria-busy]="busy()">
            @if (busy()) {
              <span class="spinner" aria-hidden="true"></span> Scanning…
            } @else {
              Scan
            }
          </button>
        </div>
        <p class="hint" id="url-hint">Paste the full address, including https://</p>
        @if (error()) {
          <p class="error" id="url-error" role="alert">
            <app-icon name="info" /><span>{{ error() }}</span>
          </p>
        }
        <div class="examples">
          <span>Try an example:</span>
          @for (ex of examples; track ex) {
            <button type="button" class="chip" [disabled]="busy()" (click)="scanUrl(ex)">
              {{ ex }}
            </button>
          }
        </div>
      </form>
    </section>

    <div class="result-area" aria-live="polite" [attr.aria-busy]="busy()">
      @if (busy()) {
        <div class="skeleton" aria-hidden="true"></div>
        <span class="visually-hidden">Scanning…</span>
      } @else if (result(); as scan) {
        <app-scan-result [scan]="scan" />
        @if (suggestedUrl(); as next) {
          <div class="rescan">
            <span
              >This URL was typed without http:// or https://. Scan the full address instead?</span
            >
            <button type="button" class="btn btn-secondary btn-sm" (click)="scanUrl(next)">
              Scan {{ next }}
            </button>
          </div>
        }
      }
    </div>

    <section class="result-area" aria-labelledby="coverage-title">
      <h2 class="section-title" id="coverage-title">What gets a verdict</h2>
      <ul class="coverage">
        <li>
          <app-icon name="home" />
          <span
            ><strong>Bare homepages</strong>Like https://www.example.com. Judged as legitimate or
            phishing.</span
          >
        </li>
        <li>
          <app-icon name="path" />
          <span
            ><strong>Paths or queries</strong>Like /signin or ?id=7. Not classified: the training
            data has no legitimate examples.</span
          >
        </li>
        <li>
          <app-icon name="scheme" />
          <span
            ><strong>No http:// or https://</strong>Not classified: the model would have to guess
            the scheme.</span
          >
        </li>
      </ul>
    </section>
  `,
})
export class ScanPageComponent {
  private readonly scans = inject(ScanService);

  readonly examples = EXAMPLES;

  // A [formGroup] binding is what turns (ngSubmit) into a handled event; a bare
  // <form> with only ReactiveFormsModule would fall through to a native submit.
  readonly form = new FormGroup({
    url: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(2048)],
    }),
  });
  readonly url = this.form.controls.url;
  readonly busy = signal(false);
  readonly error = signal('');
  readonly invalid = signal(false);
  readonly result = signal<ScanResult | null>(null);

  /**
   * Offered, never applied: on a scheme-less warning the user may re-scan with
   * https:// themselves. Prefixing it silently would hide that the model's
   * verdict depends on a guess.
   */
  readonly suggestedUrl = computed(() => {
    const r = this.result();
    if (!r || r.result !== 'warning' || r.context?.scheme_supplied !== false) return null;
    // A scheme-less deep link would only warn again with https://, so offer nothing.
    if (r.context?.is_bare_homepage === false) return null;
    return `https://${r.url.trim()}`;
  });

  scanUrl(url: string): void {
    this.url.setValue(url);
    this.submit();
  }

  submit(): void {
    const url = this.url.value.trim();
    if (!url) {
      this.fail('Enter a URL to scan.');
      return;
    }
    if (url.length > 2048) {
      this.fail('URL is too long (2048 characters at most).');
      return;
    }

    this.busy.set(true);
    this.error.set('');
    this.invalid.set(false);
    this.result.set(null);
    this.scans.scan(url).subscribe({
      next: (res) => {
        this.result.set(res.scan);
        this.busy.set(false);
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Scan failed.'));
        this.busy.set(false);
      },
    });
  }

  private fail(message: string): void {
    this.error.set(message);
    this.invalid.set(true);
  }
}
