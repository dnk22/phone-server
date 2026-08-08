import { type ListFeaturesParams } from '../types/feature.types'

export const featureQueryKeys = {
  all: ['admin-features'] as const,
  lists: () => [...featureQueryKeys.all, 'list'] as const,
  list: (params: ListFeaturesParams) =>
    [...featureQueryKeys.lists(), params] as const,
  details: () => [...featureQueryKeys.all, 'detail'] as const,
  detail: (featureCode: string) =>
    [...featureQueryKeys.details(), featureCode] as const,
  permissions: (featureCode: string) =>
    [...featureQueryKeys.all, 'permissions', featureCode] as const,
}
