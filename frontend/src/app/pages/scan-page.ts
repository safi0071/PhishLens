import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ScanResult } from '../core/api.types';
import { apiErrorMessage } from '../core/api-error';
import { ScanService } from '../core/scan.service';
import { ScanResultComponent } from '../shared/scan-result';

/** Posts `{url}` to /api/scan and renders `response.scan`. */
@Component({
  selector: 'app-scan-page',
  imports: [ReactiveFormsModule, ScanResultComponent],
  template: `
    <section class="panel">
      <h2>Scan a URL</h2>
      <p class="muted">
        The URL is analysed by its surface form only; the page is not fetched. Bare homepages get a
        verdict. URLs with a path or query are outside what the training data covers and are
        reported as not classified.
      </p>
      <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
        <label for="url">URL</label>
        <input
          id="url"
          type="text"
          inputmode="url"
          formControlName="url"
          placeholder="https://www.example.com"
          autocomplete="off"
        />
        <div class="actions">
          <button type="submit" [disabled]="busy()">{{ busy() ? 'Scanning…' : 'Scan' }}</button>
        </div>
      </form>
      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }
    </section>

    @if (result(); as scan) {
      <app-scan-result [scan]="scan" />
    }
  `,
})
export class ScanPageComponent {
  private readonly scans = inject(ScanService);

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
  readonly result = signal<ScanResult | null>(null);

  submit(): void {
    const url = this.url.value.trim();
    if (!url) {
      this.error.set('Enter a URL to scan.');
      return;
    }
    if (url.length > 2048) {
      this.error.set('URL is too long (2048 characters at most).');
      return;
    }

    this.busy.set(true);
    this.error.set('');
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
}
