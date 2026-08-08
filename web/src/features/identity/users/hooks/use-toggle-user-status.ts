import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { usersApi } from '../api/users.api'
import { usersQueryKeys } from '../api/users.query-keys'

type ToggleUserStatusVariables = {
  userId: string
  isActive: boolean
}

export function useToggleUserStatus() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ userId, isActive }: ToggleUserStatusVariables) =>
      isActive ? usersApi.deactivate(userId) : usersApi.activate(userId),
    onSuccess: (user) => {
      queryClient.invalidateQueries({ queryKey: usersQueryKeys.lists() })
      queryClient.setQueryData(usersQueryKeys.detail(user.id), user)
      toast.success(
        `User ${user.email} ${user.is_active ? 'activated' : 'deactivated'}.`
      )
    },
  })
}
