declare const __NCA_CHECKOUT_REVISION__: string
const repository = 'https://github.com/Aldy0125/netconfig-auditor'
const destinations = [
  { name: 'Repository', suffix: '' },
  { name: 'Main branch commits', suffix: '/commits/main/' },
  { name: 'Branches', suffix: '/branches' },
  { name: 'Pull requests', suffix: '/pulls' },
  { name: 'Workflow runs', suffix: '/actions' },
]
export default function RevisionPanel() {
  return <section className="panel" aria-labelledby="revision-title">
    <div className="panel-heading"><div><h2 id="revision-title">Source revision</h2><p className="muted">Checkout metadata captured when the development server or build starts.</p></div><span className="status-label">Snapshot</span></div>
    <dl className="inventory-metadata"><div><dt>Repository</dt><dd className="mono-text">Aldy0125/netconfig-auditor</dd></div><div><dt>Checkout commit</dt><dd className="mono-text" data-testid="checkout-revision">{__NCA_CHECKOUT_REVISION__ || 'Unavailable'}</dd></div></dl>
    <div className="audit-records">{destinations.map(item => <div className="audit-record" key={item.suffix}><a className="panel-link" href={repository + item.suffix} target="_blank" rel="noreferrer">{item.name} (opens in new tab)</a></div>)}</div>
    <p className="panel-note">The checkout commit does not prove a clean working tree or current remote head. Follow repository links for current GitHub information. No credentials, Git commands or repository writes are accepted by this page.</p>
  </section>
}
