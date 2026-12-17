import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { getDeclaredInventory, InventoryAccessError } from '../../services/api'
import type { DeclaredInventory } from '../../types/api'

type InventoryState =
  | { kind: 'locked' }
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; data: DeclaredInventory }

export default function InfrastructureInventory() {
  const [state, setState] = useState<InventoryState>({ kind: 'locked' })
  const [selected, setSelected] = useState('')
  const request = useRef<AbortController | null>(null)
  const input = useRef<HTMLInputElement>(null)

  useEffect(() => () => request.current?.abort(), [])

  async function load(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const token = input.current?.value.trim()
    if (!token) return
    if (input.current) input.current.value = ''
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setSelected('')
    setState({ kind: 'loading' })
    try {
      const data = await getDeclaredInventory(token, controller.signal)
      if (controller.signal.aborted) return
      setSelected(data.items[0]?.name ?? '')
      setState({ kind: 'ready', data })
    } catch (error) {
      if (controller.signal.aborted) return
      const status = error instanceof InventoryAccessError ? error.status : 0
      setState({ kind: 'error', message: status === 401
        ? 'Authentication failed. Enter a valid API token.'
        : status === 503 ? 'Private API authentication is not configured or the service is unavailable.'
        : status === 403 ? 'Use the private workspace over HTTPS or local loopback.'
        : 'Inventory unavailable. Check the local API connection and try again.' })
    }
  }

  function lock() {
    request.current?.abort()
    setSelected('')
    setState({ kind: 'locked' })
  }

  const device = state.kind === 'ready' ? state.data.items.find(item => item.name === selected) : undefined
  return (
    <section className="panel inventory-panel" aria-labelledby="inventory-heading">
      <div className="panel-heading">
        <div>
          <h2 id="inventory-heading">Declared device inventory</h2>
          <p className="muted">Authenticated read-only view of the configured manifest. Not live discovery.</p>
        </div>
        <span className="status-label">Read-only</span>
      </div>
      {state.kind === 'ready' ? (
        <>
          <div className="inventory-toolbar">
            <p role="status">{state.data.total} declared devices</p>
            <button className="secondary-button" type="button" onClick={lock}>Clear inventory</button>
          </div>
          {device ? (
            <>
              <div className="inventory-selector">
                <label htmlFor="inventory-device">Select device</label>
                <select id="inventory-device" value={selected} onChange={e => setSelected(e.target.value)}>
                  {state.data.items.map(item => <option key={item.name} value={item.name}>{item.name}</option>)}
                </select>
              </div>
              <dl className="inventory-metadata">
                <div><dt>Device type</dt><dd>{device.device_type}</dd></div>
                <div><dt>Management IP</dt><dd className="mono-text">{device.management_ip}</dd></div>
                <div><dt>Router ID</dt><dd className="mono-text">{device.router_id ?? 'Not declared'}</dd></div>
                <div><dt>Connection status</dt><dd>Unknown (not measured)</dd></div>
              </dl>
              <div className="inventory-details">
                <div>
                  <h3>Declared interfaces</h3>
                  <dl className="inventory-rows">
                    {device.interfaces.map((iface, i) => <div key={i}><dt className="mono-text">{iface.name}</dt><dd className="mono-text">{iface.ipv4_address ?? 'Not declared'}</dd></div>)}
                  </dl>
                  {!device.interfaces.length && <p className="muted">No interfaces declared.</p>}
                </div>
                <div>
                  <h3>OSPF networks</h3>
                  <p className="muted">OSPF {device.ospf.enabled ? 'enabled in declaration' : 'disabled in declaration'}</p>
                  <dl className="inventory-rows">
                    {device.ospf.networks.map((network, i) => <div key={i}><dt className="mono-text">{network.prefix}</dt><dd>Area {network.area}</dd></div>)}
                  </dl>
                  {!device.ospf.networks.length && <p className="muted">No networks declared.</p>}
                </div>
              </div>
            </>
          ) : <p className="muted">No devices are declared in this manifest.</p>}
          <p className="panel-note">Source: authenticated device manifest API. Clearing the view or leaving the workspace removes the loaded data. To reload, authenticate again.</p>
        </>
      ) : state.kind === 'loading' ? (
        <div className="inventory-toolbar">
          <p role="status">Loading declared inventory…</p>
          <button type="button" className="secondary-button" onClick={lock}>Cancel</button>
        </div>
      ) : (
        <form className="inventory-access" onSubmit={load} autoComplete="off">
          {state.kind === 'error' && <p role="alert" className="inventory-error">{state.message}</p>}
          <label htmlFor="inventory-token">Private API token</label>
          <div className="inventory-access-controls">
            <input ref={input} type="password" id="inventory-token" autoComplete="off" required aria-describedby="inventory-help" />
            <button type="submit" className="secondary-button">Load inventory</button>
          </div>
          <p id="inventory-help" className="muted">Use the token configured on your local FastAPI server. It is used for one same-origin request, then cleared; never stored in browser storage. No router commands are sent.</p>
        </form>
      )}
    </section>
  )
}
