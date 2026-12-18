import { Component, computed, input } from '@angular/core';
import { ScanLike } from '../core/api.types';
import { present } from '../core/presentation';
import { IconComponent } from './icon';

/** Compact form of the three-path rule for catalogue rows. Icon + word, never colour alone. */
@Component({
  selector: 'app-verdict-badge',
  imports: [IconComponent],
  template: `<span
    class="badge"
    [class.tone-legitimate]="p().tone === 'legitimate'"
    [class.tone-phishing]="p().tone === 'phishing'"
    [class.tone-neutral]="p().tone === 'neutral'"
  >
    @switch (p().tone) {
      @case ('legitimate') {
        <app-icon name="check" />
      }
      @case ('phishing') {
        <app-icon name="alert" />
      }
      @default {
        <app-icon name="unknown" />
      }
    }
    {{ p().label }}</span
  >`,
})
export class VerdictBadgeComponent {
  readonly scan = input.required<Pick<ScanLike, 'result' | 'confidence'>>();
  readonly p = computed(() => present(this.scan()));
}
