import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import type { AuditDetail, AuditHistoryItem, AuditListResponse, AuditQuery, AuditStatus } from '../../types/api'
import { getPrivateAuditHistory, getPrivateAuditDetail, InventoryAccessError } from '../../services/api'
import { formatUtcDate } from '../../utils/formatDate'

const initialQuery: AuditQuery = { device: '', status: '', offset: 0 }
type View = { kind: 'locked' | 'loading' } | { kind: 'error'; message: string } | { kind: 'ready'; data: AuditListResponse }
type Detail = { kind: 'idle' | 'loading' } | { kind: 'error'; message: string } | { kind: 'ready'; data: AuditDetail }

function errorMessage(error: unknown) {
  const code = error instanceof InventoryAccessError ? error.status : 0
  if (code === 401) return 'Authentication failed. Enter a valid API token.'
  if (code === 503) return 'Private API authentication is not configured or the service is unavailable.'
  if (code === 403) return 'Use the private workspace over HTTPS or local loopback.'
  if (code === 404) return 'This audit report is no longer available.'
  return 'Audit evidence unavailable. Check the API connection and try again.'
}

export default function AuditBrowser() {
  const [view, setView] = useState<View>({ kind: 'locked' })
  const [detail, setDetail] = useState<Detail>({ kind: 'idle' })
  const [query, setQuery] = useState<AuditQuery>(initialQuery)
  const [appliedQuery, setAppliedQuery] = useState<AuditQuery>(initialQuery)
  const detailPanel = useRef<HTMLElement>(null)
  const credential = useRef('')
  const field = useRef<HTMLInputElement>(null)
  const request = useRef<AbortController | null>(null)

  useEffect(() => () => {
    request.current?.abort()
    credential.current = ''
  }, [])

  useEffect(() => {
    if (detail.kind === 'loading') detailPanel.current?.focus()
  }, [detail.kind])

  function begin() {
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    return controller
  }

  function clear() {
    request.current?.abort()
    credential.current = ''
    setView({ kind: 'locked' })
    setDetail({ kind: 'idle' })
    setQuery(initialQuery)
    setAppliedQuery(initialQuery)
  }

  async function load(next: AuditQuery) {
    const controller = begin()
    setQuery(next)
    setAppliedQuery(next)
    setDetail({ kind: 'idle' })
    setView({ kind: 'loading' })
    try {
      const data = await getPrivateAuditHistory(credential.current, next, controller.signal)
      if (!controller.signal.aborted) setView({ kind: 'ready', data })
    } catch (error) {
      if (!controller.signal.aborted) {
        credential.current = ''
        setView({ kind: 'error', message: errorMessage(error) })
      }
    }
  }

  function authenticate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const token = field.current?.value.trim()
    if (!token) return
    if (field.current) field.current.value = ''
    credential.current = token
    void load(initialQuery)
  }

  async function openDetail(item: AuditHistoryItem) {
    const controller = begin()
    setDetail({ kind: 'loading' })
    try {
      const data = await getPrivateAuditDetail(credential.current, item.device, item.run_id, controller.signal)
      if (!controller.signal.aborted) setDetail({ kind: 'ready', data })
    } catch (error) {
      if (controller.signal.aborted) return
      if (error instanceof InventoryAccessError && error.status === 401) {
        credential.current = ''
        setView({ kind: 'error', message: errorMessage(error) })
        setDetail({ kind: 'idle' })
      } else setDetail({ kind: 'error', message: errorMessage(error) })
    }
  }

  return (
    <section className="panel audit-browser" aria-labelledby="audit-browser-heading">
      <div className="panel-heading">
        <div><h2 id="audit-browser-heading">Recorded audit history</h2><p className="muted">Authenticated reports, not live device status. One record per device and run.</p></div>
        <span className="status-label">Read-only</span>
      </div>
      {view.kind === 'loading' ? (
        <div className="inventory-toolbar"><p role="status">Loading audit history…</p><button className="secondary-button" type="button" onClick={clear}>Cancel</button></div>
      ) : view.kind === 'ready' ? (
        <>
          <div className="inventory-toolbar">
            <p role="status">{view.data.total} matching audit runs</p>
            <button className="secondary-button" type="button" onClick={clear}>Lock audit history</button>
          </div>
          <form className="audit-filters" onSubmit={event => { event.preventDefault(); void load({ ...query, offset: 0 }) }}>
            <div><label htmlFor="audit-device">Device (exact name)</label><input id="audit-device" value={query.device} onChange={event => setQuery({ ...query, device: event.target.value })} /></div>
            <div><label htmlFor="audit-status">Audit status</label><select id="audit-status" value={query.status} onChange={event => setQuery({ ...query, status: event.target.value as AuditStatus | '' })}><option value="">All statuses</option><option value="compliant">Compliant</option><option value="drift">Drift</option><option value="invalid">Invalid</option></select></div>
            <button type="submit" className="secondary-button">Apply filters</button>
          </form>
          {view.data.items.length ? (
            <div className="audit-records">
              {view.data.items.map(item => (
                <article className="audit-record" key={JSON.stringify([item.device, item.run_id])}>
                  <div className="audit-record-heading"><strong>{item.device}</strong><span className={'text-' + item.status}>{item.status}</span></div>
                  <p className="mono-text">{item.run_id}</p>
                  <p className="muted">{formatUtcDate(item.generated_at, true)}</p>
                  <dl className="audit-record-metrics"><div><dt>Compliance score</dt><dd>{item.compliance_score_percent.toFixed(2)}%</dd></div><div><dt>Changes</dt><dd>{item.total_changes}</dd></div></dl>
                  <button className="secondary-button" type="button" onClick={() => void openDetail(item)} aria-label={'View audit ' + item.device + ' ' + item.run_id}>View details</button>
                </article>
              ))}
            </div>
          ) : <p className="muted" role="status">No audit runs match the applied filters.</p>}
          <div className="audit-pagination">
            <span className="muted">{view.data.items.length ? view.data.offset + 1 : 0}–{view.data.offset + view.data.items.length} of {view.data.total}</span>
            {view.data.offset > 0 && <button type="button" className="secondary-button" onClick={() => void load({ ...appliedQuery, offset: Math.max(0, view.data.offset - 10) })}>Previous page</button>}
            {view.data.offset + view.data.items.length < view.data.total && <button type="button" className="secondary-button" onClick={() => void load({ ...appliedQuery, offset: view.data.offset + 10 })}>Next page</button>}
          </div>
          {detail.kind !== 'idle' && <section ref={detailPanel} tabIndex={-1} className="audit-detail" aria-labelledby="audit-detail-title">
            <div className="inventory-toolbar"><h3 id="audit-detail-title">Audit detail</h3><button className="secondary-button" type="button" onClick={() => { request.current?.abort(); setDetail({ kind: 'idle' }) }}>Close detail</button></div>
            {detail.kind === 'loading' ? <p role="status">Loading audit detail…</p> : detail.kind === 'error' ? <p role="alert" className="inventory-error">{detail.message}</p> : detail.kind === 'ready' && <>
              <p className="mono-text">{detail.data.device} · {detail.data.run_id}</p>
              <dl className="inventory-metadata">
                <div><dt>Desired entries</dt><dd>{detail.data.desired_entries}</dd></div><div><dt>Actual entries</dt><dd>{detail.data.actual_entries}</dd></div>
                <div><dt>Exact matches</dt><dd>{detail.data.exact_matches}</dd></div><div><dt>Added / removed / modified</dt><dd>{detail.data.added} / {detail.data.removed} / {detail.data.modified}</dd></div>
              </dl>
              <h3>Recorded configuration differences</h3>
              {detail.data.changes.length ? detail.data.changes.map((change, i) => <div className="audit-change" key={i}>
                <p><strong>{change.change_type}</strong> · Line {change.line_number}</p>
                {change.path.length > 0 && <p className="muted mono-text">{change.path.join(' / ')}</p>}
                {change.previous_command !== null && <><p className="muted">Previous command</p><pre>{change.previous_command}</pre></>}
                <p className="muted">Recorded command</p><pre>{change.command}</pre>
              </div>) : <p className="muted">No differences recorded for this report.</p>}
            </>}
          </section>}
          <p className="panel-note">The API token stays in this page's memory for filtering and details only. Lock the view or leave this workspace to clear it. Configuration evidence is private; do not share screenshots.</p>
        </>
      ) : (
        <form className="inventory-access" onSubmit={authenticate} autoComplete="off">
          {view.kind === 'error' && <p role="alert" className="inventory-error">{view.message}</p>}
          <label htmlFor="audit-token">Private API token</label>
          <div className="inventory-access-controls"><input id="audit-token" ref={field} type="password" required autoComplete="off" aria-describedby="audit-help" /><button type="submit" className="secondary-button">Load audit history</button></div>
          <p id="audit-help" className="muted">Use your local API token. It remains in memory only while this workspace is open; it is never saved in browser storage or sent to another origin.</p>
        </form>
      )}
    </section>
  )
}
