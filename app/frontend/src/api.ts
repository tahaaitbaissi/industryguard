import type {
  Alert,
  Asset,
  CompleteWorkOrderInput,
  CreateModelInput,
  CreateSiteInput,
  InferenceHealth,
  LoginResponse,
  ModelVersion,
  ReportSummary,
  Site,
  UserProfile,
  WorkOrder,
} from './types';

/**
 * Single place for gateway access and token persistence.
 *
 * Every request goes through `request`, so Authorization headers, error bodies and
 * session expiry are handled consistently across the console.
 */

const configuredBaseUrl = import.meta.env.VITE_API_URL;
const runtimeOrigin = typeof window === 'undefined' ? 'http://localhost:9080' : window.location.origin;
export const API_BASE_URL = (
  configuredBaseUrl === undefined
    ? 'http://localhost:9080'
    : configuredBaseUrl.trim() || runtimeOrigin
).replace(/\/+$/, '');

const ACCESS_TOKEN_KEY = 'accessToken';
export const AUTH_EXPIRED_EVENT = 'industryguard:auth-expired';

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/* ------------------------------------------------------------------ */
/* Token handling                                                      */
/* ------------------------------------------------------------------ */

export function getStoredToken(): string | null {
  try {
    const token = window.localStorage.getItem(ACCESS_TOKEN_KEY);
    return token && token.trim() ? token : null;
  } catch {
    return null;
  }
}

export function hasStoredSession(): boolean {
  return getStoredToken() !== null;
}

function storeToken(token: string): void {
  try {
    window.localStorage.setItem(ACCESS_TOKEN_KEY, token);
  } catch {
    throw new ApiError(
      'The browser blocked local storage, so the session could not be saved.',
      0,
    );
  }
}

function clearToken(): void {
  try {
    window.localStorage.removeItem(ACCESS_TOKEN_KEY);
  } catch {
    // Nothing else can be done if storage is unavailable.
  }
}

function expireSession(): void {
  clearToken();
  window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
}

/** Clears the local session. The gateway uses stateless JWTs, so there is nothing to revoke. */
export function logout(): void {
  clearToken();
}

/* ------------------------------------------------------------------ */
/* Transport                                                           */
/* ------------------------------------------------------------------ */

interface RequestOptions {
  method?: 'GET' | 'POST';
  body?: unknown;
  /** Send the bearer token when one is stored. Defaults to true. */
  auth?: boolean;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, auth = true } = options;
  const headers = new Headers({ Accept: 'application/json' });
  const token = auth ? getStoredToken() : null;

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (body !== undefined) {
    headers.set('Content-Type', 'application/json');
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(
      `Cannot reach the IndustryGuard gateway at ${API_BASE_URL}. ` +
        'Check that the backend is running and that VITE_API_URL points to it.',
      0,
    );
  }

  if (response.status === 401 && token) {
    expireSession();
  }

  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response), response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError('The gateway returned a response that could not be parsed.', response.status);
  }
}

async function readErrorMessage(response: Response): Promise<string> {
  const fallback =
    response.status === 401
      ? 'Your session is not valid. Sign in again.'
      : `Request failed (${response.status}${response.statusText ? ` ${response.statusText}` : ''}).`;

  try {
    const payload: unknown = await response.json();
    if (payload && typeof payload === 'object') {
      const problem = payload as {
        title?: unknown;
        detail?: unknown;
        instance?: unknown;
        message?: unknown;
        error?: unknown;
      };
      if (typeof problem.detail === 'string' && problem.detail.trim()) {
        const title =
          typeof problem.title === 'string' && problem.title.trim()
            ? `${problem.title.trim()}: `
            : '';
        return `${title}${problem.detail.trim()}`;
      }
      if (typeof problem.message === 'string' && problem.message.trim()) {
        return problem.message;
      }
      if (typeof problem.error === 'string' && problem.error.trim()) {
        return problem.error;
      }
    }
  } catch {
    // Empty or non-JSON error body; use the status-based fallback.
  }

  return fallback;
}

/* ------------------------------------------------------------------ */
/* Endpoints                                                           */
/* ------------------------------------------------------------------ */

export async function login(email: string, password: string): Promise<LoginResponse> {
  const result = await request<LoginResponse>('/api/v1/auth/login', {
    method: 'POST',
    body: { email, password },
    auth: false,
  });

  if (!result.accessToken) {
    throw new ApiError('The gateway did not return an access token.', 500);
  }

  storeToken(result.accessToken);
  return result;
}

export function getCurrentUser(): Promise<UserProfile> {
  return request<UserProfile>('/api/v1/auth/me');
}

export function listSites(): Promise<Site[]> {
  return request<Site[]>('/api/v1/sites');
}

export function createSite(input: CreateSiteInput): Promise<Site> {
  return request<Site>('/api/v1/sites', { method: 'POST', body: input });
}

export function listAssets(): Promise<Asset[]> {
  return request<Asset[]>('/api/v1/assets');
}

export function listOpenAlerts(): Promise<Alert[]> {
  return request<Alert[]>('/api/v1/alerts?status=OPEN');
}

export function listAlerts(): Promise<Alert[]> {
  return request<Alert[]>('/api/v1/alerts');
}

export function acknowledgeAlert(alertId: string): Promise<Alert> {
  return request<Alert>(`/api/v1/alerts/${encodeURIComponent(alertId)}/ack`, {
    method: 'POST',
  });
}

export function closeAlert(alertId: string): Promise<Alert> {
  return request<Alert>(`/api/v1/alerts/${encodeURIComponent(alertId)}/close`, {
    method: 'POST',
  });
}

export function listWorkOrders(): Promise<WorkOrder[]> {
  return request<WorkOrder[]>('/api/v1/work-orders');
}

export function startWorkOrder(id: string): Promise<WorkOrder> {
  return request<WorkOrder>(`/api/v1/work-orders/${encodeURIComponent(id)}/start`, {
    method: 'POST',
  });
}

export function completeWorkOrder(
  id: string,
  feedback: CompleteWorkOrderInput,
): Promise<WorkOrder> {
  return request<WorkOrder>(`/api/v1/work-orders/${encodeURIComponent(id)}/complete`, {
    method: 'POST',
    body: feedback,
  });
}

export function fetchInferenceHealth(): Promise<InferenceHealth> {
  return request<InferenceHealth>('/api/v1/platform/inference-health', { auth: false });
}

export function listModels(): Promise<ModelVersion[]> {
  return request<ModelVersion[]>('/api/v1/models');
}

export function createModel(input: CreateModelInput): Promise<ModelVersion> {
  return request<ModelVersion>('/api/v1/models', { method: 'POST', body: input });
}

export function promoteModel(id: string): Promise<ModelVersion> {
  return request<ModelVersion>(`/api/v1/models/${encodeURIComponent(id)}/promote`, {
    method: 'POST',
  });
}

export function fetchReportSummary(): Promise<ReportSummary> {
  return request<ReportSummary>('/api/v1/reports/summary');
}
