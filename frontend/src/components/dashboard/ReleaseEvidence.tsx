const reports = [
  { name: 'Normal operation baseline', path: 'reports/experiments/normal-operation/20261209/report.md', note: 'Recorded directional throughput, jitter and loss.' },
  { name: 'Three-router automation', path: 'reports/experiments/ansible-three-node/20261215/report.md', note: 'Functional checks, deployment and idempotence; single observations, not a manual speed comparison.' },
  { name: 'Backup and recovery rehearsal', path: 'reports/experiments/three-node-restore/20261215/report.md', note: 'Five disconnected-router recovery trials; not an outage measurement.' },
  { name: 'Controlled network scenarios', path: 'reports/experiments/three-scenarios/20261215/report.md', note: 'Five trials per scenario: normal, high load and fault recovery.' },
]
const root = 'https://github.com/Aldy0125/netconfig-auditor/blob/70962ffa1dc33614d2f2587da5a13eae08d8b31d/'
export default function ReleaseEvidence() {
  return <section className="panel" aria-labelledby="experiment-index-title">
    <div className="panel-heading"><div><h2 id="experiment-index-title">Experiment evidence index</h2><p className="muted">Published reports at a fixed repository revision, not a test runner.</p></div></div>
    <div className="audit-records">{reports.map(report => <article className="audit-record" key={report.path}><a className="panel-link" href={root + report.path} target="_blank" rel="noreferrer">{report.name} (opens in new tab)</a><p className="muted">{report.note}</p></article>)}</div>
    <p className="panel-note"><strong>Outstanding experiment:</strong> repeated manual versus automated configuration timing under equivalent conditions. No speedup or success-rate comparison is claimed without measurements. Live tests must run on the authorized lab host.</p>
  </section>
}
