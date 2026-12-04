import {
  Boxes,
  CircleAlert,
  Link2,
  Monitor,
  Network,
  Router,
} from 'lucide-react'

import type { DeviceListResponse } from '../../types/api'

const topologyNodes = [
  { name: 'H1', kind: 'host', segment: 'LAN 1' },
  { name: 'R1', kind: 'router', segment: '10.10.12.0/30' },
  { name: 'R2', kind: 'router', segment: 'Core Router' },
  { name: 'R3', kind: 'router', segment: '10.10.23.0/30' },
  { name: 'H2', kind: 'host', segment: 'LAN 2' },
] as const

type NetworkTopologyProps = {
  devices: DeviceListResponse | null
}

export default function NetworkTopology({
  devices,
}: NetworkTopologyProps) {
  const deviceMap = new Map(
    (devices?.items ?? []).map((device) => [device.name, device]),
  )

  return (
    <section className="panel topology-panel">
      <div className="panel-heading">
        <div className="panel-title">
          <div className="panel-icon blue">
            <Network size={19} />
          </div>
          <div>
            <h2>Network Topology</h2>
            <p>Declared Containerlab topology · 3 routers · 2 hosts</p>
          </div>
        </div>
        <span className="neutral-badge">DESIGN VIEW</span>
      </div>

      <div className="topology-summary">
        <div><Router size={16} /><strong>3</strong><span>Routers</span></div>
        <div><Monitor size={16} /><strong>2</strong><span>Hosts</span></div>
        <div><Link2 size={16} /><strong>4</strong><span>Links</span></div>
        <div><Boxes size={16} /><strong>5</strong><span>Nodes</span></div>
      </div>

      <div className="topology-stage">
        <div className="topology-stage-label">H1 — R1 — R2 — R3 — H2</div>
        <div className="topology-flow">
          {topologyNodes.map((node, index) => {
            const device = deviceMap.get(node.name)

            const state =
              node.kind === 'host'
                ? 'Defined host'
                : device?.connection_status === 'unknown'
                  ? 'State unknown'
                  : device?.connection_status ?? 'Not returned'

            const NodeIcon = node.kind === 'host' ? Monitor : Router

            return (
              <div className="topology-segment" key={node.name}>
                <div className={`topology-node ${node.kind}`}>
                  <div className="topology-node-icon">
                    <NodeIcon size={25} />
                  </div>
                  <strong>{node.name}</strong>
                  <span>{node.kind === 'host' ? 'Host' : 'FRR Router'}</span>
                  <small>{state}</small>
                </div>

                {index < topologyNodes.length - 1 && (
                  <div className="topology-connector">
                    <span />
                    <i />
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      <div className="topology-note">
        <CircleAlert size={16} />
        <span>
          This is the declared topology. Live interface and OSPF adjacency
          status have not yet been verified by the API.
        </span>
      </div>
    </section>
  )
}
