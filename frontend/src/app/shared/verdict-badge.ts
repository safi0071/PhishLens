import { Component, computed, input } from '@angular/core';
import { ScanLike } from '../core/api.types';
import { present } from '../core/presentation';

/** Compact form of the three-path rule for catalogue rows. */
@Component({
  selector: 'app-verdict-badge',
  template: `<span
    class="badge"
    [class.tone-legitimate]="p().tone === 'legitimate'"
    [class.tone-phishing]="p().tone === 'phishing'"
    [class.tone-neutral]="p().tone === 'neutral'"
    >{{ p().label }}</span
  >`,
})
export class VerdictBadgeComponent {
  readonly scan = input.required<Pick<ScanLike, 'result' | 'confidence'>>();
  readonly p = computed(() => present(this.scan()));
}
