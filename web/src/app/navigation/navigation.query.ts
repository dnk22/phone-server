import { queryOptions, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { navigationApi } from './navigation.api'

const NAVIGATION_STALE_TIME_MS = 60_000

export const navigationQueryKeys = {
  all: ['navigation'] as const,
  menus: () => [...navigationQueryKeys.all, 'menus'] as const,
}

export function navigationMenusQueryOptions() {
  return queryOptions({
    queryKey: navigationQueryKeys.menus(),
    queryFn: navigationApi.getMenus,
    staleTime: NAVIGATION_STALE_TIME_MS,
  })
}

export function useNavigationMenus(enabled = true) {
  const query = useQuery({
    ...navigationMenusQueryOptions(),
    enabled,
  })
  useQueryErrorToast(query.error, 'navigation-menus-error')
  return query
}
