/** Types for the PHP tier's JSON contract. See backend-php/src/Controllers. */

export interface User {
  id: number;
  email: string;
}

export interface AuthResponse {
  user: User;
  token: string;
}

/**
 * The fields the three-path rendering rule reads. Both a live scan response and
 * a catalogue row carry these, so one renderer serves both.
 */
export interface ScanLike {
  url: string;
  result: string;
  confidence: string;
  phishing_probability?: number | null;
  model_used?: string;
  extraction_status?: string;
  explanation?: string;
}

/** Serving-time facts about the URL's form, from the research service. */
export interface ScanContext {
  scheme_supplied?: boolean;
  has_path?: boolean;
  has_query?: boolean;
  is_bare_homepage?: boolean;
}

/** `scan` from POST /api/scan: the research service's response, passed through. */
export interface ScanResult extends ScanLike {
  context?: ScanContext;
  safe_to_block?: boolean;
  features_used?: number;
  extraction_failure_reason?: string;
}

export interface ScanResponse {
  id: number;
  scan: ScanResult;
}

/** One row of GET /api/scans. Catalogue rows carry no explanation. */
export interface ScanRecord extends ScanLike {
  id: number;
  created_at: string;
}

export interface ScanPage {
  total: number;
  limit: number;
  offset: number;
  items: ScanRecord[];
}

/** GET /api/scans/{id}: the stored row, explanation included. */
export interface ScanDetailResponse {
  scan: ScanRecord & { explanation: string; raw_response: Record<string, unknown> };
}

export interface StatsResponse {
  by_result: Record<string, number>;
  total: number;
}
