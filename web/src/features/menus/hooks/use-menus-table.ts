import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type MenuFilters } from '../schemas/menu-filters-schema'
import { type PageMeta } from '../types/menu.types'

type Navigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void
export function useMenusTable({
  meta,
  search,
  navigate,
}: {
  meta?: PageMeta
  search: MenuFilters
  navigate: Navigate
}) {
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({
    visibility: false,
  })
  const [sorting, setSorting] = useState<SortingState>(() =>
    search.sort_by && search.sort_order
      ? [
          {
            id: search.sort_by === 'sort_order' ? 'sortOrder' : search.sort_by,
            desc: search.sort_order === 'desc',
          },
        ]
      : []
  )
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>(() => {
    const filters: ColumnFiltersState = []
    if (search.search) filters.push({ id: 'name', value: search.search })
    if (search.group_code)
      filters.push({ id: 'group', value: [search.group_code] })
    if (search.product_code)
      filters.push({ id: 'product', value: [search.product_code] })
    if (typeof search.is_active === 'boolean')
      filters.push({
        id: 'status',
        value: [search.is_active ? 'active' : 'inactive'],
      })
    if (typeof search.is_visible === 'boolean')
      filters.push({
        id: 'visibility',
        value: [search.is_visible ? 'visible' : 'hidden'],
      })
    return filters
  })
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
    navigate({
      search: (prev) => ({
        ...prev,
        page: undefined,
        sort_by: sort
          ? sort.id === 'sortOrder'
            ? 'sort_order'
            : 'name'
          : undefined,
        sort_order: sort ? (sort.desc ? 'desc' : 'asc') : undefined,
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
      const value = (id: string) =>
        columnFilters.find((filter) => filter.id === id)?.value
      const single = (id: string) => {
        const values = value(id)
        return Array.isArray(values) && values.length === 1
          ? values[0]
          : undefined
      }
      const text = value('name')
      const status = single('status')
      const visibility = single('visibility')
      navigate({
        replace: true,
        search: (prev) => ({
          ...prev,
          page: undefined,
          search:
            typeof text === 'string' && text.trim() ? text.trim() : undefined,
          group_code: single('group'),
          product_code: single('product'),
          is_active: status === undefined ? undefined : status === 'active',
          is_visible:
            visibility === undefined ? undefined : visibility === 'visible',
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
    paginationConfig: {
      manual: true,
      pageCount: Math.max(1, meta?.total_pages ?? 1),
    },
  }
}
