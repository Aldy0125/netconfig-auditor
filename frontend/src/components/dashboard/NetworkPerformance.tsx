import type { ExperimentMetricSummary, PublicExperimentResponse } from '../../types/api'
import { formatUtcDate } from '../../utils/formatDate'
import DataState from './DataState'

type Props = {
  data: PublicExperimentResponse | null
  loading: boolean
  error: boolean
  onRetry: () => void
}

function formatValue(value: number) {
  return value.toLocaleString('en-US', { maximumFractionDigits: 3 })
}

function MetricComparison({
  title,
  unit,
  forward,
  reverse,
  note,
  packetTotals,
}: {
  title: string
  unit: string
  forward?: ExperimentMetricSummary
  reverse?: ExperimentMetricSummary
  note?: string
  packetTotals?: PublicExperimentResponse['protocols']['udp']
}) {
  if (!forward || !reverse) {
    return (
      <section className="metric-comparison">
        <h3>{title}</h3>
        <p className="muted">No recorded values for both directions.</p>
      </section>
    )
  }

  const maxMean = Math.max(forward.mean, reverse.mean, 0)
  return (
    <section className="metric-comparison">
      <h3>{title} <span className="unit-label">({unit})</span></h3>
      <p className="metric-scale">Scale: 0–{formatValue(maxMean)} {unit} (larger mean)</p>
      {[
        { direction: 'Forward', path: 'H1 to H2', metric: forward, totals: packetTotals?.forward },
        { direction: 'Reverse', path: 'H2 to H1', metric: reverse, totals: packetTotals?.reverse },
      ].map(({ direction, path, metric, totals }) => (
        <div className="comparison-row" key={direction}>
          <div className="comparison-label">
            <span>{direction} <small>· {path}</small></span>
            <strong>{formatValue(metric.mean)} <small>{unit}</small></strong>
          </div>
          <div className="bar-track" aria-hidden="true">
            <div className="bar-fill comparison-fill" style={{ width: `${maxMean > 0 ? (metric.mean / maxMean) * 100 : 0}%` }} />
          </div>
          <p className="comparison-stats">SD {formatValue(metric.stddev)} · Min {formatValue(metric.min)} · Max {formatValue(metric.max)} {unit}</p>
          {totals?.lost_packets_total !== undefined && totals.reported_packets_total !== undefined && (
            <p className="comparison-stats">Lost / reported packets across runs: {totals.lost_packets_total.toLocaleString('en-US')} / {totals.reported_packets_total.toLocaleString('en-US')}</p>
          )}
        </div>
      ))}
      {note && <p className="metric-context">{note}</p>}
    </section>
  )
}

export default function NetworkPerformance({ data, loading, error, onRetry }: Props) {
  return (
    <section id="baseline-experiment" className="panel performance-panel" tabIndex={-1} aria-labelledby="performance-title" aria-busy={loading}>
      <div className="panel-heading">
        <div>
          <h2 id="performance-title">Network performance evidence</h2>
          <p className="muted">Recorded normal operation experiment</p>
        </div>
        {data && <span className="status-label">{formatUtcDate(data.date)}</span>}
      </div>

      {loading ? (
        <DataState kind="loading" message="Loading experiment results" detail="Retrieving recorded TCP and UDP measurements." />
      ) : error ? (
        <DataState kind="error" message="Experiment results could not be loaded" detail="The public experiment API did not return usable data in time. Retry the request." onRetry={onRetry} />
      ) : !data ? (
        <DataState kind="empty" message="No experiment results available" detail="No recorded normal operation experiment was returned." onRetry={onRetry} />
      ) : (
        <>
          <div className="experiment-meta">
            <div><span>Runs per direction</span><strong>{data.repetitions_per_direction}</strong></div>
            <div><span>Duration per run</span><strong>{data.duration_seconds} s</strong></div>
            <div><span>Environment</span><strong>{data.environment}</strong></div>
          </div>
          <p className="chart-guide">Relative bars compare directions within each metric; a full bar is the larger mean, not 100% utilization or packet loss. SD means standard deviation.</p>
          <div className="performance-grid">
            <MetricComparison title="Mean TCP throughput" unit="Mbps" forward={data.protocols.tcp.forward.throughput_mbps} reverse={data.protocols.tcp.reverse.throughput_mbps} />
            <MetricComparison title="Mean UDP throughput" unit="Mbps" note="UDP uses the configured iPerf3 sending rate, not a maximum-capacity test." forward={data.protocols.udp.forward.throughput_mbps} reverse={data.protocols.udp.reverse.throughput_mbps} />
            <MetricComparison title="Mean UDP jitter" unit="ms" note="Lower jitter indicates less variation in packet timing." forward={data.protocols.udp.forward.jitter_ms} reverse={data.protocols.udp.reverse.jitter_ms} />
            <MetricComparison title="Mean UDP packet loss" unit="%" note="Lower loss is preferable. Mean loss is averaged per run, not calculated from the packet totals." packetTotals={data.protocols.udp} forward={data.protocols.udp.forward.packet_loss_percent} reverse={data.protocols.udp.reverse.packet_loss_percent} />
          </div>
          <div className="experiment-context">
            <h3>Method and limitations</h3>
            <p>Topology: {data.topology}. Differences are descriptive, not a statistical significance test.</p>
            <p>Measurements represent a virtualized Containerlab network running on WSL2. They do not measure physical network or internet capacity.</p>
          </div>
        </>
      )}
    </section>
  )
}
