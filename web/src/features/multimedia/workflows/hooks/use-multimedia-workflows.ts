import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { multimediaWorkflowApi } from '../api/workflow-api'
import { multimediaWorkflowQueryKeys } from '../api/workflow-query-keys'

export function useMultimediaWorkflows() {
  const query = useQuery({
    queryKey: multimediaWorkflowQueryKeys.list(),
    queryFn: multimediaWorkflowApi.list,
  })

  useQueryErrorToast(query.error, 'multimedia-workflows-list-error')

  return query
}
