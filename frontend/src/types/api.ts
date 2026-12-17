export interface DashboardSummary {
  total_audits: number
  report_files?: number
  evidence_sources?: number
  status_counts: {
    compliant: number
    drift: number
    invalid: number
  }
  average_compliance_score_percent: number | null
  devices_with_history: number
  latest_audit_at: string | null
}

export interface AuditHistoryItem {
  report_path: string
  schema_version: string
  run_id: string
  device: string
  generated_at: string
  evidence_source: string
  status: 'compliant' | 'drift' | 'invalid'
  compliance_score_percent: number
  desired_entries: number
  actual_entries: number
  exact_matches: number
  total_changes: number
  added: number
  removed: number
  modified: number
  desired_sha256: string
  actual_sha256: string
  evidence_raw_sha256: string | null
  evidence_size_bytes: number | null
}

export interface AuditListResponse {
  items: AuditHistoryItem[]
  total: number
  limit: number
  offset: number
}

export interface DeviceSummary {
  name: string
  device_type: string
  management_ip: string
  router_id: string
  connection_status: string
  data_source: string
}

export interface DeviceListResponse {
  items: DeviceSummary[]
  total: number
}

export type BackupType = 'filesystem' | 'filesystem+runtime'

export type BackupIntegrityStatus = 'verified' | 'failed'

export interface BackupItem {
  backup_id: string
  device: string
  backup_type: BackupType | null
  created_at: string | null
  file_count: number | null
  total_size_bytes: number | null
  integrity_status: BackupIntegrityStatus
  verified_files: number | null
}

export interface BackupListResponse {
  items: BackupItem[]
  total: number
  limit: number
  offset: number
}


export interface ExperimentMetricSummary {
  mean: number
  stddev: number
  min: number
  max: number
}

export interface PublicExperimentDirection {
  throughput_mbps: ExperimentMetricSummary
  retransmissions_total?: number
  jitter_ms?: ExperimentMetricSummary
  packet_loss_percent?: ExperimentMetricSummary
  lost_packets_total?: number
  reported_packets_total?: number
}

export interface PublicExperimentResponse {
  experiment: string
  date: string
  environment: string
  topology: string
  duration_seconds: number
  repetitions_per_direction: number
  protocols: {
    tcp: {
      forward: PublicExperimentDirection
      reverse: PublicExperimentDirection
    }
    udp: {
      forward: PublicExperimentDirection
      reverse: PublicExperimentDirection
    }
  }
}

export interface DeclaredDevice {
  name: string
  device_type: string
  management_ip: string
  router_id: string | null
  connection_status: 'unknown'
  data_source: 'declared_manifest'
  interfaces: { name: string; ipv4_address: string | null }[]
  ospf: { enabled: boolean; networks: { prefix: string; area: string }[] }
}

export interface DeclaredInventory {
  items: DeclaredDevice[]
  total: number
}

export type AuditStatus = AuditHistoryItem['status']
export interface AuditChange {
  change_type: 'added' | 'removed' | 'modified'
  path: string[]
  command: string
  line_number: number
  previous_command: string | null
}

export interface AuditDetail extends AuditHistoryItem {
  changes: AuditChange[]
}

export interface AuditQuery {
  status: AuditStatus | ''
  device: string
  offset: number
}
