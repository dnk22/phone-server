import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { automationDeviceApi } from '../api/device-api'
import { automationDeviceQueryKeys } from '../api/device-query-keys'

export function useAutomationDevices() {
  const query = useQuery({
    queryKey: automationDeviceQueryKeys.list(),
    queryFn: automationDeviceApi.list,
    refetchInterval: 5_000,
  })

  useQueryErrorToast(query.error, 'automation-devices-list-error')
  return query
}
