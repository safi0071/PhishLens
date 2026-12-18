import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';
import { ScanLike } from '../core/api.types';
import { present } from '../core/presentation';

/**
 * Renders one scan under the three-path rule (see core/presentation.ts).
 * A verdict gets colour and a probability; everything else gets a neutral
 * panel, the words "not classified", and the service's explanation verbatim.
 */
@Component({
  selector: 'app-scan-result',
  imports: [DecimalPipe],
  template: `
    @let p = presentation();
    <section
      class="result-panel"
      [class.tone-legitimate]="p.tone === 'legitimate'"
      [class.tone-phishing]="p.tone === 'phishing'"
      [class.tone-neutral]="p.tone === 'neutral'"
      [attr.data-kind]="p.kind"
      aria-live="polite"
    >
      @if (p.kind === 'verdict') {
        <div class="eyebrow">Verdict · in distribution</div>
        <h2 class="verdict-label">{{ p.label }}</h2>
        @if (scan().phishing_probability !== null && scan().phishing_probability !== undefined) {
          <p class="probability">
            Phishing probability
            <strong>{{ (scan().phishing_probability ?? 0) * 100 | number: '1.1-1' }}%</strong>
          </p>
        }
      } @else {
        <div class="eyebrow">No verdict</div>
        <h2 class="unclassified-label">Not classified</h2>
        <p class="unclassified-note">
          @if (scan().result === 'warning') {
            The training data contains no legitimate URLs of this shape, so no safe or unsafe
            judgement is given.
          } @else {
            The research service did not return an in-distribution verdict for this scan, so no safe
            or unsafe judgement is given.
          }
        </p>
      }

      @if (scan().explanation) {
        <p class="explanation">{{ scan().explanation }}</p>
      }

      <dl class="meta">
        <dt>URL</dt>
        <dd class="url">{{ scan().url }}</dd>
        <dt>Model</dt>
        <dd>{{ scan().model_used ?? '—' }}</dd>
        <dt>Extraction</dt>
        <dd>{{ scan().extraction_status ?? '—' }}</dd>
        <dt>Confidence</dt>
        <dd>{{ scan().confidence }}</dd>
      </dl>
    </section>
  `,
})
export class ScanResultComponent {
  readonly scan = input.required<ScanLike>();
  readonly presentation = computed(() => present(this.scan()));
}
