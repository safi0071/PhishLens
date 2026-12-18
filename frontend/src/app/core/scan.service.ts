import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { ScanDetailResponse, ScanPage, ScanResponse, StatsResponse } from './api.types';

@Injectable({ providedIn: 'root' })
export class ScanService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiBaseUrl}/api`;

  scan(url: string): Observable<ScanResponse> {
    return this.http.post<ScanResponse>(`${this.base}/scan`, { url });
  }

  list(limit = 20, offset = 0): Observable<ScanPage> {
    const params = new HttpParams().set('limit', limit).set('offset', offset);
    return this.http.get<ScanPage>(`${this.base}/scans`, { params });
  }

  get(id: number): Observable<ScanDetailResponse> {
    return this.http.get<ScanDetailResponse>(`${this.base}/scans/${id}`);
  }

  stats(): Observable<StatsResponse> {
    return this.http.get<StatsResponse>(`${this.base}/stats`);
  }
}
