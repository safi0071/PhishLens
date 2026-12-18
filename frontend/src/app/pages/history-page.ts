import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ScanDetailResponse, ScanRecord, StatsResponse } from '../core/api.types';
import { apiErrorMessage } from '../core/api-error';
import { resultLabel } from '../core/presentation';
import { ScanService } from '../core/scan.service';
import { ScanResultComponent } from '../shared/scan-result';
import { VerdictBadgeComponent } from '../shared/verdict-badge';

const PAGE_SIZE = 20;

/** Lists GET /api/scans; a row expands to GET /api/scans/{id}. */
@Component({
  selector: 'app-history-page',
  imports: [DatePipe, RouterLink, ScanResultComponent, VerdictBadgeComponent],
  template: `
    <section class="panel">
      <h2>Scan history</h2>

      @if (stats(); as s) {
        <ul class="stats">
          <li>
            <strong>{{ s.total }}</strong> total
          </li>
          @for (entry of statEntries(s); track entry.key) {
            <li>
              <strong>{{ entry.count }}</strong> {{ entry.label }}
            </li>
          }
        </ul>
      }

      @if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      }

      @if (loading()) {
        <p class="muted">Loading…</p>
      } @else if (items().length === 0) {
        <p class="muted">No scans yet. <a routerLink="/scan">Scan a URL</a>.</p>
      } @else {
        <table class="history">
          <thead>
            <tr>
              <th scope="col">When</th>
              <th scope="col">URL</th>
              <th scope="col">Result</th>
              <th scope="col"><span class="visually-hidden">Details</span></th>
            </tr>
          </thead>
          <tbody>
            @for (row of items(); track row.id) {
              <tr>
                <td class="when">{{ utc(row.created_at) | date: 'short' }}</td>
                <td class="url">{{ row.url }}</td>
                <td><app-verdict-badge [scan]="row" /></td>
                <td>
                  <button type="button" class="secondary small" (click)="toggle(row)">
                    {{ openId() === row.id ? 'Hide' : 'Details' }}
                  </button>
                </td>
              </tr>
              @if (openId() === row.id) {
                <tr class="detail-row">
                  <td colspan="4">
                    @if (detail(); as d) {
                      <app-scan-result [scan]="d.scan" />
                    } @else {
                      <p class="muted">Loading…</p>
                    }
                  </td>
                </tr>
              }
            }
          </tbody>
        </table>

        <div class="pager">
          <button type="button" class="secondary" [disabled]="offset() === 0" (click)="page(-1)">
            Newer
          </button>
          <span class="muted">
            {{ offset() + 1 }}–{{ offset() + items().length }} of {{ total() }}
          </span>
          <button
            type="button"
            class="secondary"
            [disabled]="offset() + items().length >= total()"
            (click)="page(1)"
          >
            Older
          </button>
        </div>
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

  statEntries(s: StatsResponse): { key: string; label: string; count: number }[] {
    return Object.entries(s.by_result).map(([key, count]) => ({
      key,
      label: resultLabel(key).toLowerCase(),
      count,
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
