import type {
  AuditListResponse,
  BackupListResponse,
  DashboardSummary,
  DeviceListResponse,
  PublicExperimentResponse,
} from '../types/api'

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

export const getPublicDashboardSummary = () =>
  getJson<DashboardSummary>('/api/public/summary?include_counts=true')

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


export const getPublicExperiment = () =>
  getJson<PublicExperimentResponse>(
    '/api/public/experiments/normal-operation',
  )
