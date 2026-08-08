import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type SubscriptionFilters } from '../schemas/subscription-filters-schema'
import { type PageMeta } from '../types/subscription.types'

type Navigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void

export function useSubscriptionUsersTable({
  meta,
  search,
  navigate,
}: {
  meta?: PageMeta
  search: SubscriptionFilters
  navigate: Navigate
}) {
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>(() =>
    search.search ? [{ id: 'user', value: search.search }] : []
  )
  const [sorting, setSorting] = useState<SortingState>(() =>
    search.sort_by && search.sort_order
      ? [
          {
            id: search.sort_by === 'full_name' ? 'user' : 'email',
            desc: search.sort_order === 'desc',
          },
        ]
      : []
  )
  const pagination: PaginationState = useMemo(
    () => ({
      pageIndex: Math.max(0, (search.page ?? 1) - 1),
      pageSize: search.page_size ?? 20,
    }),
    [search.page, search.page_size]
  )

  const onPaginationChange: OnChangeFn<PaginationState> = (updater) => {
    const next = typeof updater === 'function' ? updater(pagination) : updater
    navigate({
      search: (prev) => ({
        ...prev,
        page: next.pageIndex ? next.pageIndex + 1 : undefined,
        page_size: next.pageSize === 20 ? undefined : next.pageSize,
      }),
    })
  }
  const onSortingChange: OnChangeFn<SortingState> = (updater) => {
    const next = typeof updater === 'function' ? updater(sorting) : updater
    setSorting(next)
    const [sort] = next
    const sortBy = sort
      ? sort.id === 'user'
        ? 'full_name'
        : 'email'
      : undefined
    navigate({
      search: (prev) => ({
        ...prev,
        page: undefined,
        sort_by: sortBy,
        sort_order: sortBy ? (sort.desc ? 'desc' : 'asc') : undefined,
      }),
    })
  }
  const onColumnFiltersChange: OnChangeFn<ColumnFiltersState> = (updater) =>
    setColumnFilters((current) =>
      typeof updater === 'function' ? updater(current) : updater
    )

  useEffect(() => {
    const pageCount = meta?.total_pages ?? 1
    if (pageCount > 0 && (search.page ?? 1) > pageCount) {
      navigate({
        replace: true,
        search: (prev) => ({
          ...prev,
          page: pageCount === 1 ? undefined : pageCount,
        }),
      })
    }
  }, [meta?.total_pages, navigate, search.page])

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      const value = columnFilters.find((filter) => filter.id === 'user')?.value
      navigate({
        replace: true,
        search: (prev) => ({
          ...prev,
          page: undefined,
          search:
            typeof value === 'string' && value.trim()
              ? value.trim()
              : undefined,
        }),
      })
    }, 350)
    return () => window.clearTimeout(timeout)
  }, [columnFilters, navigate])

  return {
    state: { sorting, pagination, columnFilters, columnVisibility },
    onStateChange: {
      onPaginationChange,
      onSortingChange,
      onColumnFiltersChange,
      onColumnVisibilityChange: setColumnVisibility,
    },
    pagination: {
      manual: true,
      pageCount: Math.max(1, meta?.total_pages ?? 1),
      className: 'mt-auto',
    },
  }
}
