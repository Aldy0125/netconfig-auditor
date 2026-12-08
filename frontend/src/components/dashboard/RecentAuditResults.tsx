import {
  ArrowUpRight,
  CheckCircle2,
  CircleAlert,
  FileText,
  XCircle,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import type { AuditHistoryItem } from '../../types/api'

type RecentAuditResultsProps = {
  audits: AuditHistoryItem[]
  loading: boolean
  formatDate: (value: string | null | undefined) => string
}

export default function RecentAuditResults({
  audits,
  loading,
  formatDate,
}: RecentAuditResultsProps) {
  return (
    <section className="panel audit-panel">
      <div className="panel-heading">
        <div className="panel-title">
          <div className="panel-icon blue">
            <FileText size={19} />
          </div>
          <div>
            <h2>Recent Audit Results</h2>
            <p>Latest recorded configuration audits</p>
          </div>
        </div>
        <Link to="/audit" className="panel-link">
          View all <ArrowUpRight size={15} />
        </Link>
      </div>

      <div className="table-scroll">
        <table className="audit-table">
          <thead>
            <tr>
              <th>Device</th>
              <th>Run ID</th>
              <th>Result</th>
              <th>Changes</th>
              <th>Generated</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {audits.map((audit) => (
              <tr
                key={`${audit.device}-${audit.run_id}-${audit.report_path}`}
              >
                <td><strong>{audit.device}</strong></td>
                <td className="mono-text">{audit.run_id}</td>
                <td>
                  <span className={`status-pill status-${audit.status}`}>
                    {audit.status === 'compliant' && <CheckCircle2 size={13} />}
                    {audit.status === 'drift' && <CircleAlert size={13} />}
                    {audit.status === 'invalid' && <XCircle size={13} />}
                    {audit.status}
                  </span>
                </td>
                <td>{audit.total_changes}</td>
                <td>{formatDate(audit.generated_at)}</td>
                <td>
                  <Link
                    className="table-link"
                    to={`/audit?device=${encodeURIComponent(audit.device)}&run_id=${encodeURIComponent(audit.run_id)}`}
                  >
                    View
                  </Link>
                </td>
              </tr>
            ))}

            {!loading && audits.length === 0 && (
              <tr>
                <td colSpan={6} className="empty-cell">
                  No audit records available.
                </td>
              </tr>
            )}

            {loading && (
              <tr>
                <td colSpan={6} className="empty-cell">
                  Loading audit records...
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
