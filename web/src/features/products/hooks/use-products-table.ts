import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type ProductFilters } from '../schemas/product-filters-schema'
import { type PageMeta } from '../types/product.types'

type ProductsTableNavigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void

type UseProductsTableParams = {
  meta?: PageMeta
  search: ProductFilters
  navigate: ProductsTableNavigate
}

const sortByByColumnId = {
  name: 'name',
  sortOrder: 'sort_order',
} as const

export function useProductsTable({
  meta,
  search,
  navigate,
}: UseProductsTableParams) {
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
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
    if (typeof search.is_active === 'boolean') {
      filters.push({
        id: 'status',
        value: [search.is_active ? 'active' : 'inactive'],
      })
    }
    if (typeof search.is_registration_enabled === 'boolean') {
      filters.push({
        id: 'registration',
        value: [search.is_registration_enabled ? 'enabled' : 'disabled'],
      })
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
        page: next.pageIndex + 1 <= 1 ? undefined : next.pageIndex + 1,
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

  const onColumnFiltersChange: OnChangeFn<ColumnFiltersState> = (updater) => {
    setColumnFilters((current) =>
      typeof updater === 'function' ? updater(current) : updater
    )
  }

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
      const searchFilter = columnFilters.find((filter) => filter.id === 'name')
      const statusFilter = columnFilters.find(
        (filter) => filter.id === 'status'
      )
      const registrationFilter = columnFilters.find(
        (filter) => filter.id === 'registration'
      )
      const statusValues = Array.isArray(statusFilter?.value)
        ? statusFilter.value
        : []
      const registrationValues = Array.isArray(registrationFilter?.value)
        ? registrationFilter.value
        : []

      navigate({
        replace: true,
        search: (prev) => ({
          ...prev,
          page: undefined,
          search:
            typeof searchFilter?.value === 'string' && searchFilter.value.trim()
              ? searchFilter.value.trim()
              : undefined,
          is_active:
            statusValues.length === 1
              ? statusValues[0] === 'active'
              : undefined,
          is_registration_enabled:
            registrationValues.length === 1
              ? registrationValues[0] === 'enabled'
              : undefined,
        }),
      })
    }, 350)

    return () => window.clearTimeout(timeout)
  }, [columnFilters, navigate])

  return {
    state: {
      sorting,
      pagination,
      columnFilters,
      columnVisibility,
    },
    onStateChange: {
      onPaginationChange,
      onColumnFiltersChange,
      onSortingChange,
      onColumnVisibilityChange: setColumnVisibility,
    },
    paginationConfig: {
      className: 'mt-auto',
      manual: true,
      pageCount: Math.max(1, meta?.total_pages ?? 1),
    },
  }
}
