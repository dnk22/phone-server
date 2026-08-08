import { useMutation, useQueryClient } from '@tanstack/react-query'
import { navigationQueryKeys } from '@/app/navigation'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { subscriptionApi } from '../api/subscription-api'
import { subscriptionQueryKeys } from '../api/subscription-query-keys'

type Action = 'cancel' | 'suspend' | 'resume'

const successMessages: Record<Action, string> = {
  cancel: 'Đã hủy subscription.',
  suspend: 'Đã tạm ngưng subscription.',
  resume: 'Đã tiếp tục subscription.',
}

function useSubscriptionLifecycle(action: Action, userId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (subscriptionId: string) =>
      subscriptionApi[action](subscriptionId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: subscriptionQueryKeys.usersLists(),
        }),
        queryClient.invalidateQueries({
          queryKey: subscriptionQueryKeys.userDetail(userId),
        }),
        queryClient.invalidateQueries({
          queryKey: navigationQueryKeys.menus(),
        }),
      ])
      toast.success(successMessages[action])
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}

export const useCancelSubscription = (userId: string) =>
  useSubscriptionLifecycle('cancel', userId)
export const useSuspendSubscription = (userId: string) =>
  useSubscriptionLifecycle('suspend', userId)
export const useResumeSubscription = (userId: string) =>
  useSubscriptionLifecycle('resume', userId)
