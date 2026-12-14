import { useEffect, useState } from 'react'

type Resource<T> =
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error' }

export function useResource<T>(load: (signal: AbortSignal) => Promise<T>) {
  const [resource, setResource] = useState<Resource<T>>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    const controller = new AbortController()
    load(controller.signal).then(
      data => { if (active) setResource({ status: 'success', data }) },
      () => { if (active) setResource({ status: 'error' }) },
    )
    return () => { active = false; controller.abort() }
  }, [load, attempt])

  function retry() {
    setResource({ status: 'loading' })
    setAttempt(value => value + 1)
  }

  return { resource, retry }
}
