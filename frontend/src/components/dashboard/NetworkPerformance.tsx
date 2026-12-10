import { Activity, ArrowDownUp, Radio } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import type {
  ExperimentMetricSummary,
  PublicExperimentResponse,
} from '../../types/api'

type Props = {
  data: PublicExperimentResponse | null
  loading: boolean
  error: string | null
}

type MetricKey =
  | 'throughput_mbps'
  | 'jitter_ms'
  | 'packet_loss_percent'

function formatValue(value: number) {
  return value.toLocaleString('id-ID', {
    maximumFractionDigits: 3,
  })
}

function MetricChart({
  title,
  unit,
  protocol,
  metric,
  data,
}: {
  title: string
  unit: string
  protocol: 'tcp' | 'udp'
  metric: MetricKey
  data: PublicExperimentResponse
}) {
  const values = [
    {
      direction: 'Forward',
      value: data.protocols[protocol].forward[metric]!.mean,
    },
    {
      direction: 'Reverse',
      value: data.protocols[protocol].reverse[metric]!.mean,
    },
  ]

  return (
    <div className="performance-chart-card">
      <h3>{title}</h3>

      <ResponsiveContainer width="100%" height={190}>
        <BarChart data={values}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="direction" tick={{ fontSize: 10 }} />
          <YAxis width={55} tick={{ fontSize: 9 }} />
          <Tooltip
            formatter={(value) => [
              `${formatValue(Number(value))} ${unit}`,
              title,
            ]}
          />
          <Bar dataKey="value" fill="#2870e8" radius={[5, 5, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function SummaryValue({
  label,
  metric,
  unit,
}: {
  label: string
  metric: ExperimentMetricSummary
  unit: string
}) {
  return (
    <div className="performance-stat">
      <span>{label}</span>
      <strong>{formatValue(metric.mean)} {unit}</strong>
      <small>SD: {formatValue(metric.stddev)} {unit}</small>
      <small>
        Min: {formatValue(metric.min)} · Max: {formatValue(metric.max)}
      </small>
    </div>
  )
}

export default function NetworkPerformance({
  data,
  loading,
  error,
}: Props) {
  if (loading) {
    return (
      <section className="panel performance-panel">
        <h2>Network Performance</h2>
        <p>Loading experiment results...</p>
      </section>
    )
  }

  if (!data || error) {
    return (
      <section className="panel performance-panel">
        <h2>Network Performance</h2>
        <p className="performance-error">
          {error ?? 'Experiment data is unavailable.'}
        </p>
      </section>
    )
  }

  const tcp = data.protocols.tcp
  const udp = data.protocols.udp

  return (
    <section className="panel performance-panel">
      <div className="panel-heading">
        <div className="panel-title">
          <div className="panel-icon cyan">
            <Activity size={19} />
          </div>
          <div>
            <h2>Network Performance</h2>
            <p>Verified normal operation experiment</p>
          </div>
        </div>
        <span className="neutral-badge">
          {data.repetitions_per_direction} RUNS / DIRECTION
        </span>
      </div>

      <div className="performance-section-heading">
        <ArrowDownUp size={16} />
        <strong>TCP Throughput</strong>
      </div>

      <div className="performance-stat-grid">
        <SummaryValue
          label="Forward"
          metric={tcp.forward.throughput_mbps}
          unit="Mbps"
        />
        <SummaryValue
          label="Reverse"
          metric={tcp.reverse.throughput_mbps}
          unit="Mbps"
        />
      </div>

      <div className="performance-chart-grid">
        <MetricChart
          title="TCP Throughput"
          unit="Mbps"
          protocol="tcp"
          metric="throughput_mbps"
          data={data}
        />
      </div>

      <div className="performance-section-heading">
        <Radio size={16} />
        <strong>UDP Performance</strong>
      </div>

      <div className="performance-stat-grid">
        <SummaryValue
          label="Forward jitter"
          metric={udp.forward.jitter_ms!}
          unit="ms"
        />
        <SummaryValue
          label="Reverse jitter"
          metric={udp.reverse.jitter_ms!}
          unit="ms"
        />
        <SummaryValue
          label="Forward packet loss"
          metric={udp.forward.packet_loss_percent!}
          unit="%"
        />
        <SummaryValue
          label="Reverse packet loss"
          metric={udp.reverse.packet_loss_percent!}
          unit="%"
        />
      </div>

      <div className="performance-chart-grid">
        <MetricChart
          title="UDP Jitter"
          unit="ms"
          protocol="udp"
          metric="jitter_ms"
          data={data}
        />
        <MetricChart
          title="UDP Packet Loss"
          unit="%"
          protocol="udp"
          metric="packet_loss_percent"
          data={data}
        />
      </div>

      <div className="performance-section-heading">
        <Activity size={16} />
        <strong>Experiment Methodology</strong>
      </div>

      <div className="performance-method">
        <span>Date: {data.date}</span>
        <span>Duration: {data.duration_seconds} seconds</span>
        <span>Environment: {data.environment}</span>
        <span>Topology: {data.topology}</span>
      </div>

      <div className="performance-disclaimer">
        Measurements represent a virtualized Containerlab network
        running on WSL2. They do not represent physical network
        or internet capacity.
      </div>
    </section>
  )
}
