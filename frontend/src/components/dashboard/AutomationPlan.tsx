import { useState } from 'react'

const base = 'ansible-playbook -i ansible/inventory/three-node.yml ansible/playbooks/configure_three_node.yml'
const operations = [
  { id: 'targets', name: 'List inventory targets', args: '--list-hosts', detail: 'Lists the playbook target hosts without executing tasks.' },
  { id: 'audit', name: 'Read-only audit preview', args: '--check', detail: 'Reads the running configuration and compares it to desired state without sending configuration or retaining evidence files.' },
  { id: 'preview', name: 'Preview missing configuration', args: '-e nca_mode=apply --check', detail: 'Runs the playbook preflight and estimates permitted missing-command changes. Does not apply router configuration. Conflicting or additional commands must stop the batch.' },
] as const

export default function AutomationPlan() {
  const [operationId, setOperationId] = useState<string>('targets')
  const operation = operations.find(item => item.id === operationId) ?? operations[0]
  const command = base + ' ' + operation.args

  function downloadPlan() {
    const content = [
      'NetConfig Auditor — local Ansible preparation',
      'Prepared command only; not executed.',
      'Target: nca-three-node lab, R1 / R2 / R3.',
      'Run from the repository root on the authorized Linux/WSL Docker host.',
      operation.name,
      operation.detail,
      '',
      command,
      '',
      'Review ansible/README.md and the target configurations before use.',
    ].join('\n')
    const url = URL.createObjectURL(new Blob([content], { type: 'text/plain;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'netconfig-ansible-' + operation.id + '.txt'
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  return (
    <section className="panel automation-panel" aria-labelledby="automation-plan-title">
      <div className="panel-heading">
        <div>
          <h2 id="automation-plan-title">Prepare an Ansible check</h2>
          <p className="muted">Generate a reviewed command for the existing three-router lab.</p>
        </div>
        <span className="status-label">Local execution only</span>
      </div>
      <dl className="inventory-metadata">
        <div><dt>Declared targets</dt><dd className="mono-text">R1 / R2 / R3</dd></div>
        <div><dt>Inventory</dt><dd className="mono-text">ansible/inventory/three-node.yml</dd></div>
        <div><dt>Lab</dt><dd className="mono-text">nca-three-node</dd></div>
        <div><dt>Execution status</dt><dd>Not executed</dd></div>
      </dl>
      <div className="inventory-selector">
        <label htmlFor="automation-operation">Operation</label>
        <select id="automation-operation" value={operationId} onChange={event => setOperationId(event.target.value)}>
          {operations.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </div>
      <p className="muted">{operation.detail}</p>
      <div className="automation-command">
        <label htmlFor="automation-command">Prepared command</label>
        <textarea id="automation-command" readOnly rows={4} value={command} spellCheck={false} />
        <button type="button" className="secondary-button" onClick={downloadPlan}>Download command plan (.txt)</button>
      </div>
      <div className="panel-note">
        <p><strong>Before running:</strong> verify that you are on the authorized Linux/WSL lab host with Docker, Python 3.11+ and Ansible Core 2.16+. Run one workflow at a time.</p>
        <p>Check mode is not proof of successful application. This interface sends no commands, makes no router changes and does not report job completion. Actual apply and restore are excluded.</p>
      </div>
    </section>
  )
}
