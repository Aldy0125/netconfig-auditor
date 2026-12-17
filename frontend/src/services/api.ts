import type {
  AuditListResponse,
  BackupListResponse,
  DashboardSummary,
  DeviceListResponse,
  DeclaredInventory,
  AuditDetail,
  AuditHistoryItem,
  AuditQuery,
} from '../types/api'
import { isPublicExperiment, isPublicSummary } from './publicResponse'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? ''
).replace(/\/+$/, '')

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: 'application/json' },
  })

  const payload: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    const detail =
      typeof payload === 'object' &&
      payload !== null &&
      'detail' in payload &&
      typeof payload.detail === 'string'
        ? payload.detail
        : `Request failed: ${response.status}`

    throw new Error(detail)
  }

  return payload as T
}

export const getDashboardSummary = () =>
  getJson<DashboardSummary>('/api/v1/dashboard/summary')

// Limit the public read-only requests, not future private write operations.
const PUBLIC_TIMEOUT_MS = 10_000

async function getPublicJson<T>(path: string, validate: (value: unknown) => value is T, signal?: AbortSignal): Promise<T> {
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.addEventListener('abort', abort, { once: true })
  if (signal?.aborted) abort()
  const timeout = window.setTimeout(abort, PUBLIC_TIMEOUT_MS)
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    })
    if (!response.ok) throw new Error('Public API request failed')
    const value: unknown = await response.json()
    if (!validate(value)) throw new Error('Invalid public API response')
    return value
  } finally {
    window.clearTimeout(timeout)
    signal?.removeEventListener('abort', abort)
  }
}

export const getPublicDashboardSummary = (signal?: AbortSignal) =>
  getPublicJson('/api/public/summary?include_counts=true', isPublicSummary, signal)

export const getAudits = (limit = 5, offset = 0) =>
  getJson<AuditListResponse>(
    `/api/v1/audits?limit=${limit}&offset=${offset}`,
  )

export const getDevices = () =>
  getJson<DeviceListResponse>('/api/v1/devices')

export const getBackups = (
  limit = 20,
  offset = 0,
  device?: string,
) => {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  if (device !== undefined) params.set('device', device)

  return getJson<BackupListResponse>(
    `/api/v1/backups?${params.toString()}`,
  )
}

export const getDevice = (name: string) =>
  getJson(`/api/v1/devices/${encodeURIComponent(name)}`)


export const getPublicExperiment = (signal?: AbortSignal) =>
  getPublicJson('/api/public/experiments/normal-operation', isPublicExperiment, signal)

export class InventoryAccessError extends Error {
  readonly status: number

  constructor(status: number) {
    super('Inventory request failed')
    this.status = status
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isString(value: unknown): value is string {
  return typeof value === 'string' && value.length > 0
}

function isOptionalString(value: unknown): boolean {
  return value === null || isString(value)
}

function isDeclaredInventory(value: unknown): value is DeclaredInventory {
  if (!isRecord(value) || !Array.isArray(value.items) || value.total !== value.items.length) return false
  const names = new Set<string>()
  return value.items.every((item: unknown) => {
    if (!isRecord(item) || !isString(item.name) || names.has(item.name) ||
        !isString(item.device_type) || !isString(item.management_ip) || !isOptionalString(item.router_id) ||
        item.connection_status !== 'unknown' || item.data_source !== 'declared_manifest' ||
        !Array.isArray(item.interfaces) || !item.interfaces.every((iface: unknown) =>
          isRecord(iface) && isString(iface.name) && isOptionalString(iface.ipv4_address)) ||
        !isRecord(item.ospf) || typeof item.ospf.enabled !== 'boolean' || !Array.isArray(item.ospf.networks) ||
        !item.ospf.networks.every((network: unknown) =>
          isRecord(network) && isString(network.prefix) && isString(network.area))) return false
    names.add(item.name)
    return true
  })
}

// Private local workspace only; never send a bearer credential to a configured external origin.
async function getPrivateJson<T>(path: string, token: string, signal: AbortSignal, validate: (value: unknown) => value is T): Promise<T> {
  if (import.meta.env.VITE_APP_MODE !== 'private') throw new InventoryAccessError(403)
  if (window.location.protocol !== 'https:' && !['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)) {
    throw new InventoryAccessError(403)
  }
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal.addEventListener('abort', abort, { once: true })
  if (signal.aborted) abort()
  const timeout = window.setTimeout(abort, 10_000)
  try {
    const response = await fetch(path, {
      method: 'GET',
      headers: { Accept: 'application/json', Authorization: `Bearer ${token}` },
      signal: controller.signal,
      cache: 'no-store',
      credentials: 'omit',
      redirect: 'error',
    })
    if (!response.ok) throw new InventoryAccessError(response.status)
    const data: unknown = await response.json()
    if (!validate(data)) throw new InventoryAccessError(502)
    return data
  } finally {
    window.clearTimeout(timeout)
    signal.removeEventListener('abort', abort)
  }
}

export function getDeclaredInventory(token: string, signal: AbortSignal) {
  return getPrivateJson('/api/v1/devices', token, signal, isDeclaredInventory)
}

const auditCounts = ['desired_entries', 'actual_entries', 'exact_matches', 'total_changes', 'added', 'removed', 'modified'] as const
function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}
function isAuditItem(value: unknown): value is AuditHistoryItem {
  if (!isRecord(value)) return false
  return ['report_path', 'schema_version', 'run_id', 'device', 'generated_at', 'evidence_source', 'desired_sha256', 'actual_sha256'].every(k => isString(value[k])) &&
    typeof value.generated_at === 'string' && Number.isFinite(Date.parse(value.generated_at)) &&
    typeof value.status === 'string' && ['compliant', 'drift', 'invalid'].includes(value.status) &&
    typeof value.compliance_score_percent === 'number' && Number.isFinite(value.compliance_score_percent) &&
    value.compliance_score_percent >= 0 && value.compliance_score_percent <= 100 &&
    auditCounts.every(k => isCount(value[k])) &&
    isOptionalString(value.evidence_raw_sha256) &&
    (value.evidence_size_bytes === null || isCount(value.evidence_size_bytes))
}
function isAuditList(value: unknown): value is AuditListResponse {
  return isRecord(value) && isCount(value.total) && isCount(value.offset) && isCount(value.limit) &&
    value.limit > 0 && Array.isArray(value.items) && value.items.length <= value.limit &&
    value.items.length <= Math.max(0, value.total - value.offset) && value.items.every(isAuditItem)
}
function isAuditDetail(value: unknown): value is AuditDetail {
  return isAuditItem(value) && isRecord(value) && Array.isArray(value.changes) &&
    value.changes.every((change: unknown) => isRecord(change) &&
      typeof change.change_type === 'string' && ['added', 'removed', 'modified'].includes(change.change_type) &&
      Array.isArray(change.path) && change.path.every((part: unknown) => typeof part === 'string') &&
      typeof change.command === 'string' && isCount(change.line_number) &&
      (change.previous_command === null || typeof change.previous_command === 'string'))
}

export async function getPrivateAuditHistory(token: string, query: AuditQuery, signal: AbortSignal) {
  const params = new URLSearchParams({ limit: '10', offset: String(query.offset) })
  if (query.status) params.set('status', query.status)
  if (query.device.trim()) params.set('device', query.device.trim())
  const result = await getPrivateJson('/api/v1/audits?' + params, token, signal, isAuditList)
  if (result.limit !== 10 || result.offset !== query.offset ||
      result.items.some(item => (query.status && item.status !== query.status) || (query.device.trim() && item.device !== query.device.trim()))) {
    throw new InventoryAccessError(502)
  }
  return result
}
export async function getPrivateAuditDetail(token: string, device: string, runId: string, signal: AbortSignal) {
  // Identifiers are individual path segments, never arbitrary URLs or dot segments.
  if (['.', '..'].includes(device) || ['.', '..'].includes(runId) || /[/\\]/.test(device + runId)) throw new InventoryAccessError(422)
  const data = await getPrivateJson('/api/v1/audits/' + encodeURIComponent(device) + '/' + encodeURIComponent(runId), token, signal, isAuditDetail)
  if (data.device !== device || data.run_id !== runId) throw new InventoryAccessError(502)
  return data
}

function isBackupList(value: unknown): value is BackupListResponse {
  return isRecord(value) && isCount(value.total) && isCount(value.offset) && isCount(value.limit) &&
    value.limit > 0 && Array.isArray(value.items) && value.items.length <= value.limit &&
    value.items.length <= Math.max(0, value.total - value.offset) && value.items.every((item: unknown) => {
      if (!isRecord(item) || !isString(item.backup_id) || !isString(item.device)) return false
      if (item.integrity_status === 'failed') {
        return ['backup_type', 'created_at', 'file_count', 'total_size_bytes', 'verified_files'].every(key => item[key] === null)
      }
      return item.integrity_status === 'verified' &&
        (item.backup_type === 'filesystem' || item.backup_type === 'filesystem+runtime') &&
        typeof item.created_at === 'string' && Number.isFinite(Date.parse(item.created_at)) &&
        isCount(item.file_count) && isCount(item.total_size_bytes) && isCount(item.verified_files) &&
        item.verified_files === item.file_count
    })
}
export async function getPrivateBackups(token: string, device: string, offset: number, signal: AbortSignal) {
  const params = new URLSearchParams({ limit: '10', offset: String(offset) })
  if (device.trim()) params.set('device', device.trim())
  const data = await getPrivateJson('/api/v1/backups?' + params, token, signal, isBackupList)
  if (data.limit !== 10 || data.offset !== offset || data.items.some(item => device.trim() && item.device !== device.trim())) throw new InventoryAccessError(502)
  return data
}
