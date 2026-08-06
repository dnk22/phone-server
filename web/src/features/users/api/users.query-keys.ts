import { type ListUsersParams } from './users.types'

export const usersQueryKeys = {
  all: ['admin-users'] as const,
  lists: () => [...usersQueryKeys.all, 'list'] as const,
  list: (params: ListUsersParams) => [...usersQueryKeys.lists(), params] as const,
  details: () => [...usersQueryKeys.all, 'detail'] as const,
  detail: (userId: string) => [...usersQueryKeys.details(), userId] as const,
  subscriptions: (userId: string) =>
    [...usersQueryKeys.detail(userId), 'subscriptions'] as const,
}
