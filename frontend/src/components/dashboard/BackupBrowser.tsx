import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import type { BackupListResponse } from '../../types/api'
import { getPrivateBackups, InventoryAccessError } from '../../services/api'
import { formatUtcDate } from '../../utils/formatDate'

type View = { kind: 'locked' | 'loading' } | { kind: 'error'; message: string } | { kind: 'ready'; data: BackupListResponse }
export default function BackupBrowser() {
  const [view, setView] = useState<View>({ kind: 'locked' })
  const [filter, setFilter] = useState('')
  const [applied, setApplied] = useState('')
  const credential = useRef('')
  const field = useRef<HTMLInputElement>(null)
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => { request.current?.abort(); credential.current = '' }, [])

  function clear() {
    request.current?.abort()
    credential.current = ''
    setFilter('')
    setApplied('')
    setView({ kind: 'locked' })
  }
  async function load(device: string, offset: number) {
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setApplied(device)
    setFilter(device)
    setView({ kind: 'loading' })
    try {
      const data = await getPrivateBackups(credential.current, device, offset, controller.signal)
      if (!controller.signal.aborted) setView({ kind: 'ready', data })
    } catch (error) {
      if (controller.signal.aborted) return
      credential.current = ''
      const status = error instanceof InventoryAccessError ? error.status : 0
      setView({ kind: 'error', message: status === 401 ? 'Authentication failed. Enter a valid API token.' : status === 403 ? 'Use the private workspace over HTTPS or local loopback.' : status === 503 ? 'Private API authentication is not configured or the service is unavailable.' : 'Backup metadata unavailable. Check the API and try again.' })
    }
  }
  function authenticate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const token = field.current?.value.trim()
    if (!token) return
    if (field.current) field.current.value = ''
    credential.current = token
    void load('', 0)
  }
  return (
    <section className="panel backup-browser" aria-labelledby="backup-browser-title">
      <div className="panel-heading">
        <div><h2 id="backup-browser-title">Verified backup metadata</h2><p className="muted">Integrity checks reported by the backend; no backup file contents.</p></div>
        <span className="status-label">Read-only</span>
      </div>
      {view.kind === 'loading' ? <div className="inventory-toolbar"><p role="status">Loading backup metadata…</p><button type="button" className="secondary-button" onClick={clear}>Cancel</button></div> :
        view.kind === 'ready' ? <>
          <div className="inventory-toolbar"><p role="status">{view.data.total} matching backup records</p><button type="button" className="secondary-button" onClick={clear}>Lock backups</button></div>
          <form className="audit-filters" onSubmit={event => { event.preventDefault(); void load(filter, 0) }}>
            <div><label htmlFor="backup-device">Device (exact name)</label><input id="backup-device" value={filter} onChange={event => setFilter(event.target.value)} /></div>
            <button type="submit" className="secondary-button">Apply device filter</button>
            <button type="button" className="secondary-button" onClick={() => void load(applied, view.data.offset)}>Refresh metadata</button>
          </form>
          {view.data.items.length ? <div className="audit-records">{view.data.items.map(item => <article className="audit-record backup-record" key={JSON.stringify([item.device, item.backup_id])}>
            <div className="audit-record-heading"><strong>{item.device}</strong><strong className={item.integrity_status === 'verified' ? 'text-compliant' : 'text-invalid'}>{item.integrity_status === 'verified' ? 'Integrity verified' : 'Integrity check failed'}</strong></div>
            <p className="mono-text">{item.backup_id}</p>
            <p className="muted">{formatUtcDate(item.created_at, true)}</p>
            <dl className="audit-record-metrics">
              <div><dt>Backup type</dt><dd>{item.backup_type ?? 'Not available'}</dd></div>
              <div><dt>Verified files</dt><dd>{item.verified_files === null ? 'Not available' : item.verified_files + ' / ' + item.file_count}</dd></div>
              <div><dt>Size (bytes)</dt><dd>{item.total_size_bytes === null ? 'Not available' : item.total_size_bytes.toLocaleString('en-US')}</dd></div>
            </dl>
          </article>)}</div> : <p role="status" className="muted">No backup records match the applied filter. Local backup storage may be empty.</p>}
          <div className="audit-pagination"><span className="muted">{view.data.items.length ? view.data.offset + 1 : 0}–{view.data.offset + view.data.items.length} of {view.data.total}</span>
            {view.data.offset > 0 && <button type="button" className="secondary-button" onClick={() => void load(applied, Math.max(0, view.data.offset - 10))}>Previous page</button>}
            {view.data.offset + view.data.items.length < view.data.total && <button type="button" className="secondary-button" onClick={() => void load(applied, view.data.offset + 10)}>Next page</button>}
          </div>
        </> : <form className="inventory-access" onSubmit={authenticate} autoComplete="off">
          {view.kind === 'error' && <p role="alert" className="inventory-error">{view.message}</p>}
          <label htmlFor="backup-token">Private API token</label>
          <div className="inventory-access-controls"><input id="backup-token" ref={field} type="password" required autoComplete="off" aria-describedby="backup-help"/><button type="submit" className="secondary-button">Load backups</button></div>
          <p id="backup-help" className="muted">Token stays only in this workspace's memory for queries. Lock or leave the workspace to clear it.</p>
        </form>}
      <div className="panel-note"><p><strong>Integrity is not recovery readiness.</strong> SHA-256 checks detect changes, not source authenticity. Verify a complete three-router set before recovery. Direct live restore is disabled.</p><p>Recovery rehearsal is documented in the <a href="https://github.com/Aldy0125/netconfig-auditor/blob/main/ansible/README.md#rehearse-recovery-from-the-backup" target="_blank" rel="noreferrer" className="panel-link">Ansible guide (opens in new tab)</a>. No restoration is initiated here.</p></div>
    </section>
  )
}
