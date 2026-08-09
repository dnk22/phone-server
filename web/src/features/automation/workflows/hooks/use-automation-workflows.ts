import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { automationWorkflowApi } from '../api/workflow-api'
import { automationWorkflowQueryKeys } from '../api/workflow-query-keys'

export function useAutomationWorkflows() {
  const query = useQuery({
    queryKey: automationWorkflowQueryKeys.list(),
    queryFn: automationWorkflowApi.list,
  })

  useQueryErrorToast(query.error, 'automation-workflows-list-error')

  return query
}
