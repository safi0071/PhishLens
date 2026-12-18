import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { environment } from '../../environments/environment';
import { ScanPageComponent } from './scan-page';

describe('ScanPageComponent', () => {
  afterEach(() => TestBed.inject(HttpTestingController).verify());

  it('posts {url} to /api/scan and renders response.scan under the three-path rule', async () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ScanPageComponent);
    const ctl = TestBed.inject(HttpTestingController);
    fixture.detectChanges();

    // Drive the real DOM: type into the input and click the submit button, so a
    // form that falls through to a native submit fails this test.
    const el = fixture.nativeElement as HTMLElement;
    const input = el.querySelector<HTMLInputElement>('#url');
    if (!input) throw new Error('no #url input');
    input.value = '  https://www.paypal.com/signin  ';
    input.dispatchEvent(new Event('input'));
    el.querySelector<HTMLButtonElement>('button[type=submit]')?.click();

    const req = ctl.expectOne(`${environment.apiBaseUrl}/api/scan`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ url: 'https://www.paypal.com/signin' });
    req.flush(
      {
        id: 3,
        scan: {
          url: 'https://www.paypal.com/signin',
          result: 'warning',
          confidence: 'none',
          phishing_probability: 0.91,
          model_used: 'url_only',
          extraction_status: 'ok',
          explanation: 'Treat this as unclassified, not as a detection.',
          safe_to_block: false,
        },
      },
      { status: 201, statusText: 'Created' },
    );
    await fixture.whenStable();
    fixture.detectChanges();

    const panel = el.querySelector('.result-panel');
    expect(panel?.classList).toContain('tone-neutral');
    expect(el.querySelector('.unclassified-label')?.textContent?.trim()).toBe('Not classified');
    expect(el.querySelector('.probability')).toBeNull();
  });

  it('shows the API error message on failure', async () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ScanPageComponent);
    const ctl = TestBed.inject(HttpTestingController);
    fixture.componentInstance.url.setValue('https://www.example.com');
    fixture.componentInstance.submit();
    ctl
      .expectOne(`${environment.apiBaseUrl}/api/scan`)
      .flush({ error: 'research service unreachable' }, { status: 502, statusText: 'Bad Gateway' });
    await fixture.whenStable();
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).querySelector('.error')?.textContent).toContain(
      'research service unreachable',
    );
  });
});
