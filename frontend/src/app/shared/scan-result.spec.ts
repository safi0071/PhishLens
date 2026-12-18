import { TestBed } from '@angular/core/testing';
import { ScanLike } from '../core/api.types';
import { ScanResultComponent } from './scan-result';
import { VerdictBadgeComponent } from './verdict-badge';

// The exact explanation the research service returns for a deep link
// (ml-service/predict.py, PATH 3). It contains the word "phishing", which is
// why these tests assert on classes and labels rather than on word absence.
const WARNING_EXPLANATION =
  'This URL has a path or query string. The training data contains no legitimate URLs of ' +
  'this shape, so the model cannot distinguish a legitimate deep link from a phishing page. ' +
  'Treat this as unclassified, not as a detection.';

const base = { model_used: 'url_only', extraction_status: 'ok' };
const LEGIT: ScanLike = {
  ...base,
  url: 'https://www.google.com',
  result: 'legitimate',
  confidence: 'normal',
  phishing_probability: 0.0123,
  explanation: 'URL is a bare homepage.',
};
const PHISH: ScanLike = {
  ...base,
  url: 'https://www.paypa1-secure.com',
  result: 'phishing',
  confidence: 'normal',
  phishing_probability: 0.9731,
  explanation: 'URL is a bare homepage.',
};
const WARNING: ScanLike = {
  ...base,
  url: 'https://www.paypal.com/signin',
  result: 'warning',
  confidence: 'none',
  phishing_probability: 0.8712, // the service sends one; it must not be shown
  explanation: WARNING_EXPLANATION,
};

function render(scan: ScanLike): HTMLElement {
  const fixture = TestBed.createComponent(ScanResultComponent);
  fixture.componentRef.setInput('scan', scan);
  fixture.detectChanges();
  return fixture.nativeElement as HTMLElement;
}

function panel(el: HTMLElement): HTMLElement {
  const p = el.querySelector<HTMLElement>('.result-panel');
  if (!p) throw new Error('no .result-panel rendered');
  return p;
}

describe('ScanResultComponent — three-path rendering in the DOM', () => {
  it('legitimate / normal renders a green verdict with its probability', () => {
    const el = render(LEGIT);
    const p = panel(el);
    expect(p.classList).toContain('tone-legitimate');
    expect(p.classList).not.toContain('tone-phishing');
    expect(p.classList).not.toContain('tone-neutral');
    expect(el.querySelector('.verdict-label')?.textContent?.trim()).toBe('Legitimate');
    expect(el.querySelector('.probability')?.textContent).toContain('1.2%');
    expect(el.querySelector('.unclassified-label')).toBeNull();
  });

  it('phishing / normal renders a red verdict with its probability', () => {
    const el = render(PHISH);
    const p = panel(el);
    expect(p.classList).toContain('tone-phishing');
    expect(p.classList).not.toContain('tone-legitimate');
    expect(p.classList).not.toContain('tone-neutral');
    expect(el.querySelector('.verdict-label')?.textContent?.trim()).toBe('Phishing');
    expect(el.querySelector('.probability')?.textContent).toContain('97.3%');
  });

  it('warning / none renders a neutral panel: no colour, no verdict, no probability', () => {
    const el = render(WARNING);
    const p = panel(el);

    expect(p.classList).toContain('tone-neutral');
    expect(p.classList).not.toContain('tone-legitimate');
    expect(p.classList).not.toContain('tone-phishing');
    expect(p.dataset['kind']).toBe('unclassified');

    expect(el.querySelector('.unclassified-label')?.textContent?.trim()).toBe('Not classified');
    expect(el.querySelector('.verdict-label')).toBeNull();
    expect(el.textContent?.toLowerCase()).toContain('not classified');

    // No probability anywhere: 87.1% on a neutral panel would be a verdict in disguise.
    expect(el.querySelector('.probability')).toBeNull();
    expect(el.textContent).not.toContain('87.1');
    expect(el.textContent).not.toContain('%');

    // The explanation is shown verbatim.
    expect(el.querySelector('.explanation')?.textContent).toBe(WARNING_EXPLANATION);
  });

  // A warning carries a probability but no valid verdict. Whatever the number,
  // the panel stays neutral: inferring a verdict from it is the failure this
  // project documents.
  for (const prob of [0, 0.0019, 0.5, 0.9981, 1, null]) {
    it(`warning / none renders neutral regardless of probability (${prob})`, () => {
      const el = render({ ...WARNING, phishing_probability: prob });
      const p = panel(el);
      expect(p.classList).toContain('tone-neutral');
      expect(p.classList).not.toContain('tone-legitimate');
      expect(p.classList).not.toContain('tone-phishing');
      expect(el.querySelector('.unclassified-label')?.textContent?.trim()).toBe('Not classified');
      expect(el.querySelector('.verdict-label')).toBeNull();
      expect(el.querySelector('.probability')).toBeNull();
      expect(el.textContent).not.toContain('%');
    });
  }

  it('a degraded (reduced-confidence) verdict also renders neutral', () => {
    const el = render({ ...PHISH, confidence: 'reduced', extraction_status: 'failed' });
    expect(panel(el).classList).toContain('tone-neutral');
    expect(el.querySelector('.verdict-label')).toBeNull();
    expect(el.querySelector('.probability')).toBeNull();
  });

  it('renders explanation text as text, never as HTML', () => {
    const el = render({ ...WARNING, explanation: '<b id="x">bold</b>' });
    expect(el.querySelector('#x')).toBeNull();
    expect(el.querySelector('.explanation')?.textContent).toBe('<b id="x">bold</b>');
  });
});

describe('VerdictBadgeComponent — three-path rule on catalogue rows', () => {
  function badge(result: string, confidence: string): HTMLElement {
    const fixture = TestBed.createComponent(VerdictBadgeComponent);
    fixture.componentRef.setInput('scan', { result, confidence });
    fixture.detectChanges();
    const b = (fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.badge');
    if (!b) throw new Error('no .badge rendered');
    return b;
  }

  it('colours the two verdicts', () => {
    expect(badge('legitimate', 'normal').classList).toContain('tone-legitimate');
    expect(badge('phishing', 'normal').classList).toContain('tone-phishing');
  });

  it('renders warning / none as a neutral "Not classified" badge', () => {
    const b = badge('warning', 'none');
    expect(b.classList).toContain('tone-neutral');
    expect(b.classList).not.toContain('tone-legitimate');
    expect(b.classList).not.toContain('tone-phishing');
    expect(b.textContent?.trim()).toBe('Not classified');
  });
});
