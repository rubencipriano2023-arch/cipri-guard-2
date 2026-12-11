// Cliente da API CIPRI Guard: tipos e chamadas HTTP num só sítio.

export type AssetKind = 'product' | 'device' | 'drone' | 'robot' | 'service'
export type Criticality = 'low' | 'medium' | 'high' | 'critical'
export type Severity = 'info' | 'low' | 'medium' | 'high' | 'critical'
export type AlertStatus = 'open' | 'acknowledged' | 'resolved'

export interface User {
  id: string
  organization_id: string
  email: string
  full_name: string
  role: 'owner' | 'admin' | 'member'
}

export interface Asset {
  id: string
  name: string
  kind: AssetKind
  version: string | null
  description: string | null
  criticality: Criticality
  created_at: string
}

export interface Alert {
  id: string
  title: string
  description: string | null
  severity: Severity
  status: AlertStatus
  source: 'manual' | 'products' | 'fleets'
  asset_id: string | null
  created_at: string
}

export interface Summary {
  total_assets: number
  assets_by_kind: Record<string, number>
  open_alerts: number
  open_alerts_by_severity: Record<string, number>
}

export type FindingStatus = 'to_review' | 'affected' | 'not_affected' | 'fixed'

export interface Component {
  id: string
  name: string
  version: string
  purl: string | null
  component_type: string
}

export interface Vulnerability {
  source_id: string
  cve_id: string | null
  summary: string | null
  cvss_score: number | null
  epss: number | null
  epss_percentile: number | null
  kev: boolean
  kev_date_added: string | null
  fixed_versions: string[]
  references: string[]
}

export interface Finding {
  id: string
  status: FindingStatus
  aware_at: string | null
  fix_available_at: string | null
  notes: string | null
  created_at: string
  component: Component
  vulnerability: Vulnerability
}

export interface SbomImportResult {
  added: number
  updated: number
  removed: number
  total: number
  with_purl: number
}

export interface ScanResult {
  components_checked: number
  vulnerabilities_found: number
  new_findings: number
  exploited: number
  alerts_created: number
  warnings: string[]
}

export interface CraDraft {
  reportable: boolean
  reason: string
  deadlines: {
    aware_at: string | null
    early_warning_due: string | null
    notification_due: string | null
    final_report_due: string | null
  }
  text: string
}

const BASE = (import.meta.env.VITE_API_URL ?? '') + '/api/v1'
const TOKEN_KEY = 'cipri-guard-token'

// O localStorage pode falhar (modo privado, permissões), por isso protegemos cada acesso.
export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* sem armazenamento: a sessão dura até fechar a página */
  }
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (init.body && typeof init.body === 'string') headers.set('Content-Type', 'application/json')

  const res = await fetch(BASE + path, { ...init, headers })
  if (res.status === 204) return undefined as T
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg: string }) => d.msg).join(' · ')
          : `Erro ${res.status}`
    throw new ApiError(res.status, message)
  }
  return data as T
}

export const api = {
  async login(email: string, password: string): Promise<void> {
    const body = new URLSearchParams({ username: email, password })
    const { access_token } = await request<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body,
    })
    setToken(access_token)
  },
  register: (data: {
    organization_name: string
    full_name: string
    email: string
    password: string
  }) => request<User>('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  me: () => request<User>('/auth/me'),
  summary: () => request<Summary>('/dashboard/summary'),

  listAssets: () => request<Asset[]>('/assets'),
  createAsset: (data: Partial<Asset>) =>
    request<Asset>('/assets', { method: 'POST', body: JSON.stringify(data) }),
  deleteAsset: (id: string) => request<void>(`/assets/${id}`, { method: 'DELETE' }),

  listAlerts: () => request<Alert[]>('/alerts'),
  createAlert: (data: { title: string; severity: Severity; asset_id: string | null }) =>
    request<Alert>('/alerts', { method: 'POST', body: JSON.stringify(data) }),
  setAlertStatus: (id: string, status: AlertStatus) =>
    request<Alert>(`/alerts/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status }) }),

  // Módulo Produtos (CRA)
  importSbom: (assetId: string, sbom: unknown) =>
    request<SbomImportResult>(`/assets/${assetId}/sbom`, { method: 'POST', body: JSON.stringify(sbom) }),
  listComponents: (assetId: string) => request<Component[]>(`/assets/${assetId}/components`),
  scan: (assetId: string) => request<ScanResult>(`/assets/${assetId}/scan`, { method: 'POST' }),
  listFindings: (assetId: string) => request<Finding[]>(`/assets/${assetId}/findings`),
  setFindingStatus: (id: string, status: FindingStatus) =>
    request<Finding>(`/findings/${id}`, { method: 'PATCH', body: JSON.stringify({ status }) }),
  craDraft: (id: string) => request<CraDraft>(`/findings/${id}/cra-draft`),
}
