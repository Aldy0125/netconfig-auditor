import type { LucideIcon } from 'lucide-react'
import { ArrowUpRight, Construction } from 'lucide-react'

interface WorkspacePageProps {
  title: string
  description: string
  icon: LucideIcon
  note: string
}

export default function WorkspacePage({
  title,
  description,
  icon: Icon,
  note,
}: WorkspacePageProps) {
  return (
    <div className="workspace-placeholder">
      <div className="page-heading">
        <div>
          <div className="eyebrow">PROJECT 4 WORKSPACE</div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
      </div>

      <section className="panel placeholder-panel">
        <div className="placeholder-icon">
          <Icon size={30} />
        </div>
        <div className="placeholder-status">
          <Construction size={15} />
          Workspace foundation
        </div>
        <h2>{title}</h2>
        <p>{note}</p>
        <div className="placeholder-divider" />
        <div className="placeholder-footer">
          <span>Interface development in progress</span>
          <ArrowUpRight size={17} />
        </div>
      </section>
    </div>
  )
}
