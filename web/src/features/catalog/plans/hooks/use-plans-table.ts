import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type PlanFilters } from '../schemas/plan-filters-schema'
import { type PageMeta } from '../types/plan.types'

type Navigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void

type Params = { meta?: PageMeta; search: PlanFilters; navigate: Navigate }

const sortByByColumnId = {
  name: 'name',
  price: 'price_amount',
  sortOrder: 'sort_order',
} as const

export function usePlansTable({ meta, search, navigate }: Params) {
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
  const [sorting, setSorting] = useState<SortingState>(() =>
    search.sort_by && search.sort_order
      ? [
          {
            id:
              search.sort_by === 'price_amount'
                ? 'price'
                : search.sort_by === 'sort_order'
                  ? 'sortOrder'
                  : search.sort_by,
            desc: search.sort_order === 'desc',
          },
        ]
      : []
  )
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>(() => {
    const filters: ColumnFiltersState = []
    if (search.search) filters.push({ id: 'name', value: search.search })
    if (search.product_code)
      filters.push({ id: 'product', value: [search.product_code] })
    for (const [id, value] of [
      ['status', search.is_active],
      ['default', search.is_default],
      ['paid', search.is_paid],
    ] as const) {
      if (typeof value === 'boolean')
        filters.push({ id, value: [value ? 'yes' : 'no'] })
    }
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
    const sortBy = sort
      ? sortByByColumnId[sort.id as keyof typeof sortByByColumnId]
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
      const value = (id: string) =>
        columnFilters.find((filter) => filter.id === id)?.value
      const single = (id: string) => {
        const values = value(id)
        return Array.isArray(values) && values.length === 1
          ? values[0]
          : undefined
      }
      const text = value('name')
      navigate({
        replace: true,
        search: (prev) => ({
          ...prev,
          page: undefined,
          search:
            typeof text === 'string' && text.trim() ? text.trim() : undefined,
          product_code: single('product'),
          is_active:
            single('status') === undefined
              ? undefined
              : single('status') === 'yes',
          is_default:
            single('default') === undefined
              ? undefined
              : single('default') === 'yes',
          is_paid:
            single('paid') === undefined ? undefined : single('paid') === 'yes',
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
      className: 'mt-auto',
      manual: true,
      pageCount: Math.max(1, meta?.total_pages ?? 1),
    },
  }
}
