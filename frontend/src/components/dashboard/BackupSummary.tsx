import {
  ArrowUpRight,
  Layers3,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import type { BackupListResponse } from '../../types/api'

type BackupSummaryProps = {
  backups: BackupListResponse | null
  loading: boolean
  formatDate: (value: string | null | undefined) => string
}

export default function BackupSummary({
  backups,
  loading,
  formatDate,
}: BackupSummaryProps) {
  const recentBackups = backups?.items ?? []

  return (
    <section className="panel backup-panel">
      <div className="panel-heading">
        <div className="panel-title">
          <div className="panel-icon cyan">
            <Layers3 size={19} />
          </div>
          <div>
            <h2>Backup Summary</h2>
            <p>Latest configuration backups and integrity verification</p>
          </div>
        </div>
        <Link to="/backup" className="panel-link">
          View all <ArrowUpRight size={15} />
        </Link>
      </div>

      <div className="topology-summary">
        <div>
          <strong>{backups?.total ?? '-'}</strong>
          <span>Total backups</span>
        </div>
        <div>
          <strong>{recentBackups[0]?.device ?? '-'}</strong>
          <span>Latest device</span>
        </div>
        <div>
          <strong>{recentBackups[0]?.integrity_status ?? '-'}</strong>
          <span>Latest integrity</span>
        </div>
        <div>
          <strong>{formatDate(recentBackups[0]?.created_at)}</strong>
          <span>Latest backup</span>
        </div>
      </div>

      <div className="table-scroll">
        <table className="audit-table">
          <thead>
            <tr>
              <th>Device</th>
              <th>Backup ID</th>
              <th>Type</th>
              <th>Files</th>
              <th>Size (bytes)</th>
              <th>Integrity</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {recentBackups.map((backup) => (
              <tr key={`${backup.device}-${backup.backup_id}`}>
                <td><strong>{backup.device}</strong></td>
                <td className="mono-text">{backup.backup_id}</td>
                <td>{backup.backup_type ?? 'Not available'}</td>
                <td>{backup.file_count ?? '-'}</td>
                <td>
                  {backup.total_size_bytes?.toLocaleString('id-ID') ?? '-'}
                </td>
                <td>
                  <span
                    className={`status-pill ${
                      backup.integrity_status === 'verified'
                        ? 'status-compliant'
                        : 'status-invalid'
                    }`}
                  >
                    {backup.integrity_status}
                  </span>
                </td>
                <td>{formatDate(backup.created_at)}</td>
              </tr>
            ))}

            {!loading && backups && recentBackups.length === 0 && (
              <tr>
                <td colSpan={7} className="empty-cell">
                  No backup records available.
                </td>
              </tr>
            )}

            {!loading && !backups && (
              <tr>
                <td colSpan={7} className="empty-cell">
                  Backup data could not be loaded.
                </td>
              </tr>
            )}

            {loading && (
              <tr>
                <td colSpan={7} className="empty-cell">
                  Loading backup records...
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
