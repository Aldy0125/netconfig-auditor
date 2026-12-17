import { useResource } from '../../hooks/useResource'
import { getPublicExperiment } from '../../services/api'
import NetworkPerformance from './NetworkPerformance'

export default function ExperimentEvidence() {
  const { resource, retry } = useResource(getPublicExperiment)
  return (
    <NetworkPerformance
      data={resource.status === 'success' ? resource.data : null}
      loading={resource.status === 'loading'}
      error={resource.status === 'error'}
      onRetry={retry}
    />
  )
}
