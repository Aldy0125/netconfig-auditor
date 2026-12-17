import type {
  AuditListResponse,
  BackupListResponse,
  DashboardSummary,
  DeviceListResponse,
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
