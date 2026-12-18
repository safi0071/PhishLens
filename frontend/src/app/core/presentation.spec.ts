import { present, resultLabel } from './presentation';

describe('present() — the three-path rendering rule', () => {
  it('path 1: legitimate / normal is a green verdict with a probability', () => {
    const p = present({ result: 'legitimate', confidence: 'normal' });
    expect(p).toEqual({
      kind: 'verdict',
      tone: 'legitimate',
      label: 'Legitimate',
      showProbability: true,
    });
  });

  it('path 2: phishing / normal is a red verdict with a probability', () => {
    const p = present({ result: 'phishing', confidence: 'normal' });
    expect(p).toEqual({
      kind: 'verdict',
      tone: 'phishing',
      label: 'Phishing',
      showProbability: true,
    });
  });

  it('path 3: warning / none is neutral, "Not classified", no probability', () => {
    const p = present({ result: 'warning', confidence: 'none' });
    expect(p).toEqual({
      kind: 'unclassified',
      tone: 'neutral',
      label: 'Not classified',
      showProbability: false,
    });
  });

  // Fail closed: nothing but the two exact (result, "normal") pairs earns colour.
  const neutralCases: [string, string][] = [
    ['phishing', 'reduced'], // research service's degraded path
    ['legitimate', 'reduced'],
    ['warning', 'normal'], // inconsistent pair: still no verdict
    ['phishing', 'none'],
    ['legitimate', 'none'],
    ['unknown', 'unknown'], // PHP tier's fallback when a field is missing
    ['', ''],
    ['Phishing', 'normal'], // exact match only
    ['legitimate', 'NORMAL'],
  ];
  for (const [result, confidence] of neutralCases) {
    it(`fails closed to neutral for result="${result}" confidence="${confidence}"`, () => {
      const p = present({ result, confidence });
      expect(p.kind).toBe('unclassified');
      expect(p.tone).toBe('neutral');
      expect(p.showProbability).toBe(false);
    });
  }

  it('labels stats keys, with anything but a verdict as "Not classified"', () => {
    expect(resultLabel('legitimate')).toBe('Legitimate');
    expect(resultLabel('phishing')).toBe('Phishing');
    expect(resultLabel('warning')).toBe('Not classified');
    expect(resultLabel('unknown')).toBe('Not classified');
  });
});
