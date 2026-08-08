import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { usersApi } from '../api/users.api'
import { usersQueryKeys } from '../api/users.query-keys'
import { type CreateUserRequest } from '../api/users.types'

export function useCreateUser() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: CreateUserRequest) => usersApi.create(payload),
    onSuccess: (user) => {
      queryClient.invalidateQueries({ queryKey: usersQueryKeys.lists() })
      queryClient.setQueryData(usersQueryKeys.detail(user.id), user)
      toast.success(`User ${user.email} created.`)
    },
  })
}
