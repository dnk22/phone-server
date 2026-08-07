import { useEffect } from 'react'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'

export function useQueryErrorToast(error: unknown, id: string): void {
  useEffect(() => {
    if (!error) return

    toast.error(getApiErrorMessage(error), { id })
  }, [error, id])
}
