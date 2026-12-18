import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';
import { ScanLike } from '../core/api.types';
import { present } from '../core/presentation';
import { IconComponent } from './icon';

let nextId = 0;

/**
 * Renders one scan under the three-path rule (see core/presentation.ts).
 *
 * A verdict gets colour, an icon, its probability and a meter. Everything else
 * gets a grey panel, the words "not classified", and the service's explanation
 * verbatim -- and no number at all, because a percentage or a meter on the
 * neutral panel would be a verdict in disguise.
 *
 * Reading order follows the decision a user is making: what is it, how sure,
 * why, then the technical record for anyone who wants it.
 */
@Component({
  selector: 'app-scan-result',
  imports: [DecimalPipe, IconComponent],
  template: `
    @let p = presentation();
    @let s = scan();
    <article
      class="result-panel"
      [class.tone-legitimate]="p.tone === 'legitimate'"
      [class.tone-phishing]="p.tone === 'phishing'"
      [class.tone-neutral]="p.tone === 'neutral'"
      [attr.data-kind]="p.kind"
      [attr.aria-labelledby]="titleId"
    >
      <header class="result-head">
        <span class="result-icon">
          @if (p.tone === 'legitimate') {
            <app-icon name="check" />
          } @else if (p.tone === 'phishing') {
            <app-icon name="alert" />
          } @else {
            <app-icon name="unknown" />
          }
        </span>
        <div>
          @if (p.kind === 'verdict') {
            <p class="eyebrow">Verdict</p>
            <h2 class="verdict-label" [id]="titleId">{{ p.label }}</h2>
            <p class="summary">
              @if (p.tone === 'legitimate') {
                The address looks like the legitimate homepages the model was trained on.
              } @else {
                The address looks like the phishing URLs the model was trained on. Be cautious
                before visiting it or entering any details.
              }
            </p>
          } @else {
            <p class="eyebrow">No verdict</p>
            <h2 class="unclassified-label" [id]="titleId">Not classified</h2>
            <p class="summary unclassified-note">
              @if (s.result === 'warning') {
                The model has no basis for a verdict on a URL of this form, so no safe or unsafe
                judgement is given.
              } @else {
                The research service did not return an in-distribution verdict for this scan, so no
                safe or unsafe judgement is given.
              }
            </p>
          }
        </div>
      </header>

      <div class="result-body">
        @if (
          p.kind === 'verdict' &&
          s.phishing_probability !== null &&
          s.phishing_probability !== undefined
        ) {
          <div>
            <p class="probability">
              <span>Phishing probability</span>
              <strong>{{ s.phishing_probability * 100 | number: '1.1-1' }}%</strong>
            </p>
            <div class="meter" aria-hidden="true">
              <div class="meter-fill" [style.width.%]="s.phishing_probability * 100"></div>
            </div>
            <div class="meter-scale" aria-hidden="true">
              <span>Unlikely</span><span>Likely</span>
            </div>
          </div>
        }

        @if (s.explanation) {
          <div>
            <h3 class="section-title">Why</h3>
            <p class="explanation">{{ s.explanation }}</p>
          </div>
        }

        <p class="caveat">
          Judged from the text of the URL only. The page itself was not fetched or inspected.
        </p>

        <details class="tech">
          <summary>Technical details</summary>
          <dl class="meta">
            <dt>URL</dt>
            <dd class="url">{{ s.url }}</dd>
            <dt>Model</dt>
            <dd>{{ s.model_used ?? '—' }}</dd>
            <dt>Extraction</dt>
            <dd>{{ s.extraction_status ?? '—' }}</dd>
            <dt>Confidence</dt>
            <dd>{{ s.confidence }}</dd>
          </dl>
        </details>
      </div>
    </article>
  `,
})
export class ScanResultComponent {
  readonly titleId = `scan-result-title-${nextId++}`;
  readonly scan = input.required<ScanLike>();
  readonly presentation = computed(() => present(this.scan()));
}
