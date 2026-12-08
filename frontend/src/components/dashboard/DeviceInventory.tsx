import {
  ArrowUpRight,
  CircleAlert,
  Router,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import type { DeviceListResponse } from '../../types/api'

type DeviceInventoryProps = {
  devices: DeviceListResponse | null
  loading: boolean
}

export default function DeviceInventory({
  devices,
  loading,
}: DeviceInventoryProps) {
  return (
    <section className="panel devices-panel">
      <div className="panel-heading">
        <div className="panel-title">
          <div className="panel-icon cyan">
            <Router size={19} />
          </div>
          <div>
            <h2>Device Inventory</h2>
            <p>Registered FRR routers</p>
          </div>
        </div>
        <Link to="/infrastructure" className="panel-link">
          View all <ArrowUpRight size={15} />
        </Link>
      </div>

      <div className="device-list">
        {(devices?.items ?? []).map((device) => (
          <div className="device-row" key={device.name}>
            <div className="device-avatar">
              <Router size={18} />
            </div>
            <div className="device-info">
              <strong>{device.name}</strong>
              <span>{device.management_ip}</span>
            </div>
            <span className="unknown-status">
              {device.connection_status}
            </span>
          </div>
        ))}

        {!loading && devices?.items.length === 0 && (
          <div className="empty-cell">
            No registered devices.
          </div>
        )}

        {loading && (
          <div className="empty-cell">
            Loading devices...
          </div>
        )}
      </div>

      <div className="device-footnote">
        <CircleAlert size={14} />
        Connection state is not yet provided by a live network agent.
      </div>
    </section>
  )
}
