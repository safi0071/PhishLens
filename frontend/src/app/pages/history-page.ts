import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ScanDetailResponse, ScanRecord, StatsResponse } from '../core/api.types';
import { apiErrorMessage } from '../core/api-error';
import { resultLabel } from '../core/presentation';
import { ScanService } from '../core/scan.service';
import { IconComponent } from '../shared/icon';
import { ScanResultComponent } from '../shared/scan-result';
import { VerdictBadgeComponent } from '../shared/verdict-badge';

const PAGE_SIZE = 20;

/** Lists GET /api/scans; a row expands to GET /api/scans/{id}. */
@Component({
  selector: 'app-history-page',
  imports: [DatePipe, RouterLink, ScanResultComponent, VerdictBadgeComponent, IconComponent],
  template: `
    <div class="page-head">
      <h1>Scan history</h1>
      <p>Every URL you have scanned, newest first.</p>
    </div>

    @if (stats(); as s) {
      <ul class="stats" aria-label="Totals">
        <li class="stat">
          <span class="stat-value">{{ s.total }}</span>
          <span class="stat-label">Total scans</span>
        </li>
        @for (entry of statEntries(s); track entry.key) {
          <li class="stat">
            <span class="stat-value">{{ entry.count }}</span>
            <span class="stat-label"
              ><span class="dot" [class]="'dot tone-' + entry.tone" aria-hidden="true"></span
              >{{ entry.label }}</span
            >
          </li>
        }
      </ul>
    }

    @if (error()) {
      <p class="error" role="alert">
        <app-icon name="info" /><span>{{ error() }}</span>
      </p>
    }

    <section class="card table-card" aria-label="Scans" [attr.aria-busy]="loading()">
      @if (loading()) {
        <div class="loading-rows" aria-hidden="true">
          <div class="skeleton"></div>
          <div class="skeleton"></div>
          <div class="skeleton"></div>
        </div>
        <span class="visually-hidden">Loading scans…</span>
      } @else if (items().length === 0) {
        <div class="empty">
          <app-icon name="inbox" />
          <h2>No scans yet</h2>
          <p>URLs you scan appear here, with their verdict and the reasoning behind it.</p>
          <a class="btn" routerLink="/scan">Scan a URL <app-icon name="arrow" /></a>
        </div>
      } @else {
        <table class="history">
          <caption class="visually-hidden">
            Scans
            {{
              offset() + 1
            }}
            to
            {{
              offset() + items().length
            }}
            of
            {{
              total()
            }}
          </caption>
          <thead>
            <tr>
              <th scope="col">URL</th>
              <th scope="col">Result</th>
              <th scope="col">Scanned</th>
              <th scope="col"><span class="visually-hidden">Details</span></th>
            </tr>
          </thead>
          <tbody>
            @for (row of items(); track row.id) {
              <tr [class.is-open]="openId() === row.id">
                <td class="url">
                  <span [title]="row.url">{{ row.url }}</span>
                </td>
                <td class="result"><app-verdict-badge [scan]="row" /></td>
                <td class="when">
                  <time [attr.datetime]="utc(row.created_at)">{{
                    utc(row.created_at) | date: 'MMM d, y, h:mm a'
                  }}</time>
                </td>
                <td class="actions">
                  <button
                    type="button"
                    class="btn btn-ghost btn-sm"
                    [attr.aria-expanded]="openId() === row.id"
                    [attr.aria-controls]="'scan-detail-' + row.id"
                    (click)="toggle(row)"
                  >
                    {{ openId() === row.id ? 'Hide' : 'Details' }}
                    <span class="visually-hidden">for {{ row.url }}</span>
                    <app-icon name="chevron" />
                  </button>
                </td>
              </tr>
              @if (openId() === row.id) {
                <tr class="detail-row" [id]="'scan-detail-' + row.id">
                  <td colspan="4">
                    @if (detail(); as d) {
                      <app-scan-result [scan]="d.scan" />
                    } @else {
                      <div class="skeleton" aria-hidden="true"></div>
                      <span class="visually-hidden">Loading…</span>
                    }
                  </td>
                </tr>
              }
            }
          </tbody>
        </table>

        <nav class="pager" aria-label="Pages">
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            [disabled]="offset() === 0"
            (click)="page(-1)"
          >
            Newer
          </button>
          <span class="muted">
            {{ offset() + 1 }}–{{ offset() + items().length }} of {{ total() }}
          </span>
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            [disabled]="offset() + items().length >= total()"
            (click)="page(1)"
          >
            Older
          </button>
        </nav>
      }
    </section>
  `,
})
export class HistoryPageComponent implements OnInit {
  private readonly scans = inject(ScanService);

  readonly items = signal<ScanRecord[]>([]);
  readonly total = signal(0);
  readonly offset = signal(0);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly stats = signal<StatsResponse | null>(null);
  readonly openId = signal<number | null>(null);
  readonly detail = signal<ScanDetailResponse | null>(null);

  ngOnInit(): void {
    this.load();
    this.scans.stats().subscribe({
      next: (s) => this.stats.set(s),
      error: () => this.stats.set(null),
    });
  }

  /**
   * Tiles for GET /api/stats. Keys that are not a verdict (`warning`, `unknown`)
   * are merged into one grey "Not classified" tile, in a fixed order.
   */
  statEntries(s: StatsResponse): { key: string; label: string; tone: string; count: number }[] {
    const order = ['legitimate', 'phishing', 'unclassified'];
    const counts = new Map<string, number>();
    for (const [key, count] of Object.entries(s.by_result)) {
      const k = key === 'legitimate' || key === 'phishing' ? key : 'unclassified';
      counts.set(k, (counts.get(k) ?? 0) + count);
    }
    return order.map((key) => ({
      key,
      label: key === 'unclassified' ? 'Not classified' : resultLabel(key),
      tone: key === 'unclassified' ? 'neutral' : key,
      count: counts.get(key) ?? 0,
    }));
  }

  /** SQLite's datetime('now') is UTC as `YYYY-MM-DD HH:MM:SS`, without the zone. */
  utc(createdAt: string): string {
    return /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(createdAt)
      ? `${createdAt.replace(' ', 'T')}Z`
      : createdAt;
  }

  page(direction: 1 | -1): void {
    this.offset.set(Math.max(0, this.offset() + direction * PAGE_SIZE));
    this.load();
  }

  toggle(row: ScanRecord): void {
    if (this.openId() === row.id) {
      this.openId.set(null);
      return;
    }
    this.openId.set(row.id);
    this.detail.set(null);
    this.scans.get(row.id).subscribe({
      next: (d) => {
        if (this.openId() === row.id) this.detail.set(d);
      },
      error: (err: unknown) => this.error.set(apiErrorMessage(err, 'Could not load that scan.')),
    });
  }

  private load(): void {
    this.loading.set(true);
    this.error.set('');
    this.openId.set(null);
    this.scans.list(PAGE_SIZE, this.offset()).subscribe({
      next: (res) => {
        this.items.set(res.items);
        this.total.set(res.total);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Could not load scan history.'));
        this.loading.set(false);
      },
    });
  }
}
