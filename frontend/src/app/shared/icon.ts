import { Component, input } from '@angular/core';

export type IconName =
  | 'shield'
  | 'check'
  | 'alert'
  | 'unknown'
  | 'home'
  | 'path'
  | 'scheme'
  | 'chevron'
  | 'inbox'
  | 'info'
  | 'arrow';

/**
 * Inline stroke icons (24px grid, currentColor). Decorative by default: every
 * use sits beside a text label, so the icon is hidden from assistive tech and
 * colour is never the only signal.
 */
@Component({
  selector: 'app-icon',
  host: { style: 'display: contents' },
  template: `
    <svg
      class="icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      @switch (name()) {
        @case ('shield') {
          <path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.4 7.5 9.5 4.3-1.1 7.5-4.9 7.5-9.5V6L12 3Z" />
          <circle cx="11" cy="11" r="3" />
          <path d="m13.2 13.2 2.3 2.3" />
        }
        @case ('check') {
          <circle cx="12" cy="12" r="9" />
          <path d="m8 12.5 2.7 2.7L16 9.8" />
        }
        @case ('alert') {
          <path
            d="M10.3 4.2 2.8 17.3A2 2 0 0 0 4.5 20.3h15a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0Z"
          />
          <path d="M12 9.5v4" />
          <path d="M12 17h.01" />
        }
        @case ('unknown') {
          <circle cx="12" cy="12" r="9" />
          <path d="M9.6 9.4a2.5 2.5 0 0 1 4.8.9c0 1.7-2.4 2.2-2.4 3.7" />
          <path d="M12 17h.01" />
        }
        @case ('home') {
          <path d="M4 11 12 4l8 7" />
          <path d="M6 9.5V20h12V9.5" />
        }
        @case ('path') {
          <path d="M9 15 15 9" />
          <path d="M11 6.5 13 4.5a4 4 0 0 1 5.7 5.7l-2 2" />
          <path d="m13 17.5-2 2a4 4 0 0 1-5.7-5.7l2-2" />
        }
        @case ('scheme') {
          <rect x="5" y="11" width="14" height="9" rx="2" />
          <path d="M8 11V8a4 4 0 0 1 8 0v3" />
        }
        @case ('chevron') {
          <path class="chev" d="m6 9 6 6 6-6" />
        }
        @case ('inbox') {
          <path d="M3 13h5l1.5 3h5L16 13h5" />
          <path d="M5.5 5h13L21 13v6H3v-6l2.5-8Z" />
        }
        @case ('info') {
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5" />
          <path d="M12 8h.01" />
        }
        @case ('arrow') {
          <path d="M5 12h14" />
          <path d="m13 6 6 6-6 6" />
        }
      }
    </svg>
  `,
})
export class IconComponent {
  readonly name = input.required<IconName>();
}
