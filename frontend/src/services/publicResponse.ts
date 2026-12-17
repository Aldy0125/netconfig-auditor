import type { DashboardSummary, PublicExperimentResponse } from '../types/api'

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function nonnegative(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0
}

function count(value: unknown): value is number {
  return nonnegative(value) && Number.isSafeInteger(value)
}

function date(value: unknown): value is string {
  return typeof value === 'string' && Number.isFinite(Date.parse(value))
}

function nonempty(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0
}

export function isPublicSummary(value: unknown): value is DashboardSummary {
  if (!record(value) || !record(value.status_counts)) return false
  const { compliant, drift, invalid } = value.status_counts
  const score = value.average_compliance_score_percent
  return count(value.total_audits) &&
    count(compliant) && count(drift) && count(invalid) &&
    compliant + drift + invalid === value.total_audits &&
    count(value.devices_with_history) && value.devices_with_history <= value.total_audits &&
    (value.report_files === undefined || (count(value.report_files) && value.report_files >= value.total_audits)) &&
    (value.evidence_sources === undefined || count(value.evidence_sources)) &&
    (score === null || (nonnegative(score) && score <= 100)) &&
    (value.latest_audit_at === null || date(value.latest_audit_at))
}

function metric(value: unknown, maximum = Infinity): boolean {
  if (!record(value)) return false
  const { min, max, mean, stddev } = value
  return nonnegative(min) && nonnegative(max) && nonnegative(mean) &&
    nonnegative(stddev) && min <= mean && mean <= max && max <= maximum
}

function direction(value: unknown, udp: boolean): boolean {
  if (!record(value) || !metric(value.throughput_mbps)) return false
  if (!udp) return value.retransmissions_total === undefined || count(value.retransmissions_total)
  if (!metric(value.jitter_ms) || !metric(value.packet_loss_percent, 100)) return false
  const { lost_packets_total: lost, reported_packets_total: reported } = value
  return (lost === undefined && reported === undefined) ||
    (count(lost) && count(reported) && lost <= reported)
}

export function isPublicExperiment(value: unknown): value is PublicExperimentResponse {
  if (!record(value) || !record(value.protocols)) return false
  const { tcp, udp } = value.protocols
  return value.experiment === 'normal-operation' &&
    date(value.date) && nonempty(value.environment) && nonempty(value.topology) &&
    nonnegative(value.duration_seconds) && value.duration_seconds > 0 &&
    count(value.repetitions_per_direction) && value.repetitions_per_direction > 0 &&
    record(tcp) && direction(tcp.forward, false) && direction(tcp.reverse, false) &&
    record(udp) && direction(udp.forward, true) && direction(udp.reverse, true)
}
