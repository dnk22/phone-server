import { type ListPlansParams } from '../types/plan.types'

export const planQueryKeys = {
  all: ['admin-plans'] as const,
  lists: () => [...planQueryKeys.all, 'list'] as const,
  list: (params: ListPlansParams) =>
    [...planQueryKeys.lists(), params] as const,
  details: () => [...planQueryKeys.all, 'detail'] as const,
  detail: (planId: string) => [...planQueryKeys.details(), planId] as const,
}
