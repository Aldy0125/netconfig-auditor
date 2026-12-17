import type {
  AuditListResponse,
  BackupListResponse,
  DashboardSummary,
  DeviceListResponse,
  DeclaredInventory,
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
export async function getDeclaredInventory(token: string, signal: AbortSignal): Promise<DeclaredInventory> {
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
    const response = await fetch('/api/v1/devices', {
      method: 'GET',
      headers: { Accept: 'application/json', Authorization: `Bearer ${token}` },
      signal: controller.signal,
      cache: 'no-store',
      credentials: 'omit',
      redirect: 'error',
    })
    if (!response.ok) throw new InventoryAccessError(response.status)
    const data: unknown = await response.json()
    if (!isDeclaredInventory(data)) throw new InventoryAccessError(502)
    return data
  } finally {
    window.clearTimeout(timeout)
    signal.removeEventListener('abort', abort)
  }
}
