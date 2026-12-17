import { useState } from 'react'
import { scenarioEvidence } from '../../data/scenarioEvidence'

const metrics = [
  { key: 'tcp_mbps', label: 'TCP throughput', unit: 'Mbps' },
  { key: 'rtt_ms', label: 'Round-trip latency', unit: 'ms' },
  { key: 'udp_mbps', label: 'UDP throughput', unit: 'Mbps' },
  { key: 'udp_jitter_ms', label: 'UDP jitter', unit: 'ms' },
  { key: 'udp_loss_pct', label: 'UDP packet loss', unit: '%' },
  { key: 'ping_loss_pct', label: 'ICMP packet loss', unit: '%' },
] as const
const scenarios = [
  { key: 'normal', label: 'Normal operation' },
  { key: 'high', label: 'High traffic load' },
  { key: 'fault', label: 'After recovery' },
] as const
const recovery = [
  { key: 'detection_s', label: 'Fault detection' },
  { key: 'ansible_s', label: 'Ansible execution' },
  { key: 'recovery_s', label: 'Two-way service recovery' },
] as const
const source = 'https://github.com/Aldy0125/netconfig-auditor/blob/82c8dd76337707715b4f8250fab6967e3617c473/reports/experiments/three-scenarios/20261215/report.md'
const format = (value: number) => value.toLocaleString('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 })

export default function ScenarioComparison() {
  const [metricIndex, setMetricIndex] = useState(0)
  const metric = metrics[metricIndex]
  const rows = scenarioEvidence.filter(row => row.metric === metric.key)
  const max = Math.max(...rows.map(row => row.mean), 0)
  const normal = scenarioEvidence.filter(row => row.metric === 'tcp_mbps' && row.scenario === 'normal')
  const high = scenarioEvidence.filter(row => row.metric === 'tcp_mbps' && row.scenario === 'high')
  const drop = 100 * (1 - high.reduce((a, r) => a + r.mean, 0) / normal.reduce((a, r) => a + r.mean, 0))
  return (
    <section id="controlled-experiments" tabIndex={-1} className="panel scenario-panel" aria-labelledby="scenario-title">
      <div className="panel-heading">
        <div>
          <h2 id="scenario-title">Controlled network experiments</h2>
          <p className="muted">Published lab measurements · 15 December 2026</p>
        </div>
        <span className="status-label">Recorded snapshot</span>
      </div>
      <div className="scenario-insight">
        <div>
          <span className="metric-label">TCP throughput reduction under load</span>
          <strong className="scenario-value">{drop.toFixed(1)}%</strong>
          <p className="muted">Mean across both directions, compared with the shaped normal scenario.</p>
        </div>
        <p>R2 egress links were shaped to 25 Mbps. Background UDP traffic was about 20 Mbps per direction. Five trials per scenario; traffic after recovery was measured only once service returned.</p>
      </div>
      <div className="scenario-toolbar">
        <label htmlFor="scenario-metric">Compare metric</label>
        <select id="scenario-metric" value={metricIndex} onChange={event => setMetricIndex(Number(event.target.value))}>
          {metrics.map((item, index) => <option key={item.key} value={index}>{item.label} ({item.unit})</option>)}
        </select>
      </div>
      <p className="metric-scale">Mean scale: 0 to {format(max)} {metric.unit}. SD is sample standard deviation. Each direction has five trials.</p>
      <div className="scenario-comparison">
        {scenarios.map(scenario => (
          <section className="scenario-row" key={scenario.key}>
            <h3>{scenario.label}</h3>
            {(['forward', 'reverse'] as const).map(direction => {
              const row = rows.find(item => item.scenario === scenario.key && item.direction === direction)
              if (!row) return <p key={direction}>Measurement unavailable.</p>
              return (
                <div className="scenario-direction" key={direction}>
                  <div className="comparison-label">
                    <span>{direction === 'forward' ? 'H1 to H2' : 'H2 to H1'}</span>
                    <strong>{format(row.mean)} {metric.unit}</strong>
                  </div>
                  <div className="bar-track" aria-hidden="true"><div className="bar-fill comparison-fill" style={{width: max > 0 ? `${100 * row.mean / max}%` : '0%'}} /></div>
                  <p className="comparison-stats">SD {format(row.sd)} · Min {format(row.min)} · Max {format(row.max)}</p>
                </div>
              )
            })}
          </section>
        ))}
      </div>
      <div className="scenario-recovery">
        <h3>Fault recovery timing</h3>
        <dl>
          {recovery.map(item => {
            const row = scenarioEvidence.find(value => value.metric === item.key)
            return <div key={item.key}><dt>{item.label}</dt><dd>{row ? `${format(row.mean)} s` : 'Unavailable'}{row && <span className="recovery-spread">SD {format(row.sd)} s</span>}</dd></div>
          })}
        </dl>
        <p className="muted">The timing intervals overlap and must not be added. Recovery requires three consecutive successful ping replies in each direction. Manual versus automated configuration timing has not been measured in this dataset.</p>
      </div>
      <p className="panel-note">Isolated WSL2 lab, not production capacity. These results are not directly comparable to the unshaped 9 December baseline below. The snapshot is bundled from published aggregate statistics, not live telemetry.</p>
      <a className="panel-link" href={source} target="_blank" rel="noopener noreferrer">Read published experiment report (opens in new tab)</a>
    </section>
  )
}
