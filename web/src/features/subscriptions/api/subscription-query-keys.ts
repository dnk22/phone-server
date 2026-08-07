import { type ListSubscriptionUsersParams } from '../types/subscription.types'

export const subscriptionQueryKeys = {
  all: ['admin-subscriptions'] as const,
  usersLists: () => [...subscriptionQueryKeys.all, 'users-list'] as const,
  usersList: (params: ListSubscriptionUsersParams) =>
    [...subscriptionQueryKeys.usersLists(), params] as const,
  userDetails: () => [...subscriptionQueryKeys.all, 'user-detail'] as const,
  userDetail: (userId: string) =>
    [...subscriptionQueryKeys.userDetails(), userId] as const,
}
