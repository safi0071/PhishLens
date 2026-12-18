import { ScanLike } from './api.types';

/**
 * The three-path rendering rule. This is a correctness requirement, not styling.
 *
 *   result       confidence  ->  rendered as
 *   legitimate   normal          green verdict
 *   phishing     normal          red verdict
 *   warning      none            neutral panel, "not classified", no colour
 *
 * PhiUSIIL contains zero legitimate URLs with a path or query, so the model has
 * no basis for a verdict on a deep link. A red or green badge on a `warning`
 * would assert a judgement the research shows is unsupportable.
 *
 * The rule fails closed: ONLY the two exact (result, normal) pairs earn a
 * coloured verdict. Anything else -- `warning`, the research service's
 * `reduced` confidence, the PHP tier's `unknown` fallback, or a value added
 * later -- renders as neutral. The phishing probability is likewise shown only
 * with a verdict: a percentage on the neutral panel would be a verdict in
 * disguise.
 */
export type Presentation =
  | {
      kind: 'verdict';
      tone: 'legitimate' | 'phishing';
      label: string;
      showProbability: true;
    }
  | {
      kind: 'unclassified';
      tone: 'neutral';
      label: 'Not classified';
      showProbability: false;
    };

export function present(scan: Pick<ScanLike, 'result' | 'confidence'>): Presentation {
  if (scan.confidence === 'normal') {
    if (scan.result === 'legitimate') {
      return { kind: 'verdict', tone: 'legitimate', label: 'Legitimate', showProbability: true };
    }
    if (scan.result === 'phishing') {
      return { kind: 'verdict', tone: 'phishing', label: 'Phishing', showProbability: true };
    }
  }
  return { kind: 'unclassified', tone: 'neutral', label: 'Not classified', showProbability: false };
}

/** Wording for a `by_result` key from GET /api/stats. */
export function resultLabel(result: string): string {
  if (result === 'legitimate') return 'Legitimate';
  if (result === 'phishing') return 'Phishing';
  return 'Not classified';
}
