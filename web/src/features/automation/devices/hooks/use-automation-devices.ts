import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { automationDeviceApi } from '../api/device-api'
import { automationDeviceQueryKeys } from '../api/device-query-keys'
import { DEVICE_REFETCH_INTERVAL_MS } from '../constants/device.constants'

export function useAutomationDevices() {
  const query = useQuery({
    queryKey: automationDeviceQueryKeys.list(),
    queryFn: automationDeviceApi.list,
    refetchInterval: DEVICE_REFETCH_INTERVAL_MS,
  })

  useQueryErrorToast(query.error, 'automation-devices-list-error')
  return query
}
