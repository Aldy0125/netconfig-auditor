import { Monitor, Waypoints } from 'lucide-react'
import type { DeviceListResponse } from '../../types/api'

const topologyNodes = [
  { name: 'H1', kind: 'host' },
  { name: 'R1', kind: 'router' },
  { name: 'R2', kind: 'router' },
  { name: 'R3', kind: 'router' },
  { name: 'H2', kind: 'host' },
] as const

export default function NetworkTopology({ devices }: { devices: DeviceListResponse | null }) {
  const deviceMap = new Map((devices?.items ?? []).map(device => [device.name, device]))

  return (
    <section id="network-topology" tabIndex={-1} className="panel topology-panel" aria-labelledby="topology-title">
      <div className="panel-heading">
        <div>
          <h2 id="topology-title">Declared network topology</h2>
          <p className="muted">Containerlab · FRRouting · OSPF Area 0</p>
        </div>
        <span className="status-label">Design view</span>
      </div>
      <p className="topology-summary">{topologyNodes.filter(node => node.kind === 'router').length} routers · {topologyNodes.filter(node => node.kind === 'host').length} hosts · {topologyNodes.length - 1} links · {topologyNodes.length} nodes</p>
      <ol className="topology-flow" aria-label="Declared path from host H1 through routers R1, R2, R3 to host H2">
        {topologyNodes.map((node, index) => {
          const device = deviceMap.get(node.name)
          const Icon = node.kind === 'host' ? Monitor : Waypoints
          return (
            <li className="topology-segment" key={node.name}>
              <div className="topology-node">
                <span className={`topology-symbol ${node.kind}`}><Icon size={26} strokeWidth={1.6} aria-hidden="true" /></span>
                <div className="topology-node-label">
                  <strong>{node.name}</strong>
                  <span>{node.kind === 'host' ? 'Linux host' : 'FRR router'}</span>
                  {device && <small>Connection: {device.connection_status}</small>}
                </div>
              </div>
              {index < topologyNodes.length - 1 && <span className="topology-connector" aria-hidden="true" />}
            </li>
          )
        })}
      </ol>
      <p className="panel-note"><strong>Declared, not live.</strong> The API does not verify interface connectivity or OSPF adjacency.</p>
    </section>
  )
}
