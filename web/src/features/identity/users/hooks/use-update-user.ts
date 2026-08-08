import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { usersApi } from '../api/users.api'
import { usersQueryKeys } from '../api/users.query-keys'
import { type UpdateUserRequest } from '../api/users.types'

type UpdateUserVariables = {
  userId: string
  payload: UpdateUserRequest
}

export function useUpdateUser() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ userId, payload }: UpdateUserVariables) =>
      usersApi.update(userId, payload),
    onSuccess: (user) => {
      queryClient.invalidateQueries({ queryKey: usersQueryKeys.lists() })
      queryClient.setQueryData(usersQueryKeys.detail(user.id), user)
      toast.success(`User ${user.email} updated.`)
    },
  })
}
