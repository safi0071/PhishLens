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

  // Regression guard: phishing_probability is already P(phishing) on a 0-1 scale.
  // The UI must show it as-is (0.0019 -> 0.2%), never 1 - p (99.8%, "100%"),
  // and must take the verdict from result/confidence, read from response.scan.
  it('renders phishing_probability 0.0019 as a legitimate verdict with a low figure', async () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ScanPageComponent);
    const ctl = TestBed.inject(HttpTestingController);
    fixture.componentInstance.url.setValue('https://www.google.com');
    fixture.componentInstance.submit();
    ctl.expectOne(`${environment.apiBaseUrl}/api/scan`).flush(
      {
        id: 19,
        scan: {
          url: 'https://www.google.com',
          result: 'legitimate',
          confidence: 'normal',
          phishing_probability: 0.0019,
          model_used: 'url_only',
          extraction_status: 'ok',
          explanation: 'URL is a bare homepage.',
          safe_to_block: false,
        },
      },
      { status: 201, statusText: 'Created' },
    );
    await fixture.whenStable();
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const panel = el.querySelector('.result-panel');
    expect(panel?.classList).toContain('tone-legitimate');
    expect(panel?.classList).not.toContain('tone-phishing');
    expect(el.querySelector('.verdict-label')?.textContent?.trim()).toBe('Legitimate');
    expect(el.querySelector('.probability')?.textContent).toContain('0.2%');
    expect(el.textContent).not.toContain('99.8');
    expect(el.textContent).not.toContain('100');
  });

  // A scheme-less warning offers a re-scan with https://, but only on the user's
  // click: the panel stays neutral and nothing is re-sent automatically.
  async function scanAndFlush(
    url: string,
    scan: Record<string, unknown>,
  ): Promise<{ el: HTMLElement; ctl: HttpTestingController }> {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ScanPageComponent);
    const ctl = TestBed.inject(HttpTestingController);
    fixture.componentInstance.url.setValue(url);
    fixture.componentInstance.submit();
    ctl
      .expectOne(`${environment.apiBaseUrl}/api/scan`)
      .flush(
        { id: 1, scan: { url, model_used: 'url_only', extraction_status: 'ok', ...scan } },
        { status: 201, statusText: 'Created' },
      );
    await fixture.whenStable();
    fixture.detectChanges();
    return { el: fixture.nativeElement as HTMLElement, ctl };
  }

  it('offers, but does not perform, a re-scan with https:// for a scheme-less warning', async () => {
    const { el, ctl } = await scanAndFlush('www.google.com', {
      result: 'warning',
      confidence: 'none',
      phishing_probability: 1,
      context: { scheme_supplied: false },
    });
    expect(el.querySelector('.result-panel')?.classList).toContain('tone-neutral');
    expect(el.querySelector('.probability')).toBeNull();
    const btn = el.querySelector<HTMLButtonElement>('.rescan button');
    expect(btn?.textContent).toContain('Scan https://www.google.com');
    ctl.expectNone(`${environment.apiBaseUrl}/api/scan`);

    btn?.click();
    const req = ctl.expectOne(`${environment.apiBaseUrl}/api/scan`);
    expect(req.request.body).toEqual({ url: 'https://www.google.com' });
  });

  it('does not offer a re-scan when the scheme was supplied', async () => {
    const { el } = await scanAndFlush('https://www.paypal.com/signin', {
      result: 'warning',
      confidence: 'none',
      phishing_probability: 0.9,
      context: { scheme_supplied: true },
    });
    expect(el.querySelector('.result-panel')?.classList).toContain('tone-neutral');
    expect(el.querySelector('.rescan')).toBeNull();
  });

  it('does not offer a re-scan for a scheme-less deep link, which would warn again', async () => {
    const { el } = await scanAndFlush('example.com/login', {
      result: 'warning',
      confidence: 'none',
      phishing_probability: 0.9,
      context: { scheme_supplied: false, is_bare_homepage: false },
    });
    expect(el.querySelector('.rescan')).toBeNull();
  });

  it('does not offer a re-scan on a verdict', async () => {
    const { el } = await scanAndFlush('https://www.google.com', {
      result: 'legitimate',
      confidence: 'normal',
      phishing_probability: 0.0019,
      context: { scheme_supplied: true },
    });
    expect(el.querySelector('.rescan')).toBeNull();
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
