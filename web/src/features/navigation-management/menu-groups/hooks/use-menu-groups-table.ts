import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type MenuGroupFilters } from '../schemas/menu-group-filters-schema'
import { type PageMeta } from '../types/menu-group.types'

type Navigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void

export function useMenuGroupsTable({
  meta,
  search,
  navigate,
}: {
  meta?: PageMeta
  search: MenuGroupFilters
  navigate: Navigate
}) {
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>(() =>
    search.search ? [{ id: 'group_name', value: search.search }] : []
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
  const onColumnFiltersChange: OnChangeFn<ColumnFiltersState> = (updater) =>
    setColumnFilters((current) =>
      typeof updater === 'function' ? updater(current) : updater
    )
  useEffect(() => {
    const pageCount = meta?.total_pages ?? 1
    if (pageCount > 0 && (search.page ?? 1) > pageCount)
      navigate({
        replace: true,
        search: (prev) => ({
          ...prev,
          page: pageCount === 1 ? undefined : pageCount,
        }),
      })
  }, [meta?.total_pages, navigate, search.page])
  useEffect(() => {
    const timeout = window.setTimeout(() => {
      const value = columnFilters.find(
        (filter) => filter.id === 'group_name'
      )?.value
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
    state: { pagination, columnFilters, columnVisibility },
    onStateChange: {
      onPaginationChange,
      onColumnFiltersChange,
      onColumnVisibilityChange: setColumnVisibility,
    },
    paginationConfig: {
      manual: true,
      pageCount: Math.max(1, meta?.total_pages ?? 1),
    },
  }
}
