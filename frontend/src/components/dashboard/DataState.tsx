import { CircleAlert, RefreshCw } from 'lucide-react'

type Props = {
  kind: 'loading' | 'empty' | 'error'
  message: string
  detail?: string
  onRetry?: () => void
}

export default function DataState({ kind, message, detail, onRetry }: Props) {
  return (
    <div className={`data-state data-state-${kind}`}>
      <div role={kind === 'error' ? 'alert' : 'status'}>
        <p className="state-title">
          {kind === 'error' && <CircleAlert size={18} aria-hidden="true" />}
          {message}
        </p>
        {detail && <p className="muted">{detail}</p>}
      </div>
      {onRetry && (
        <button
          className="secondary-button"
          type="button"
          onClick={event => {
            event.currentTarget.closest('section')?.focus()
            onRetry()
          }}
        >
          <RefreshCw size={16} aria-hidden="true" /> Retry
        </button>
      )}
    </div>
  )
}
