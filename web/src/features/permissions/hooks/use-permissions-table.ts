import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type PermissionFilters } from '../schemas/permission-filters-schema'
import { type PageMeta } from '../types/permission.types'

type PermissionsTableNavigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void

type UsePermissionsTableParams = {
  meta?: PageMeta
  search: PermissionFilters
  navigate: PermissionsTableNavigate
}

export function usePermissionsTable({
  meta,
  search,
  navigate,
}: UsePermissionsTableParams) {
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>(() => {
    const filters: ColumnFiltersState = []
    if (search.search) filters.push({ id: 'name', value: search.search })
    if (search.product_id) {
      filters.push({ id: 'product', value: [search.product_id] })
    }
    if (typeof search.is_active === 'boolean') {
      filters.push({
        id: 'status',
        value: [search.is_active ? 'active' : 'inactive'],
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
      const productFilter = columnFilters.find(
        (filter) => filter.id === 'product'
      )
      const statusFilter = columnFilters.find(
        (filter) => filter.id === 'status'
      )
      const productValues = Array.isArray(productFilter?.value)
        ? productFilter.value
        : []
      const statusValues = Array.isArray(statusFilter?.value)
        ? statusFilter.value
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
          product_id: productValues.length === 1 ? productValues[0] : undefined,
          is_active:
            statusValues.length === 1
              ? statusValues[0] === 'active'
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
      className: 'mt-auto',
      manual: true,
      pageCount: Math.max(1, meta?.total_pages ?? 1),
    },
  }
}
