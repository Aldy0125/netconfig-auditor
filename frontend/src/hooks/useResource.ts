import { useEffect, useState } from 'react'

type Resource<T> =
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error' }

export function useResource<T>(load: () => Promise<T>) {
  const [resource, setResource] = useState<Resource<T>>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    load().then(
      data => { if (active) setResource({ status: 'success', data }) },
      () => { if (active) setResource({ status: 'error' }) },
    )
    return () => { active = false }
  }, [load, attempt])

  function retry() {
    setResource({ status: 'loading' })
    setAttempt(value => value + 1)
  }

  return { resource, retry }
}
