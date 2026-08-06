import { useEffect, useMemo, useState } from 'react'
import {
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type RowSelectionState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'
import { type PageMeta } from '../api/users.types'
import { type UsersSearch } from '../schemas/user-filters.schema'

type UsersTableNavigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void

type UseUsersTableStateParams = {
  meta?: PageMeta
  search: UsersSearch
  navigate: UsersTableNavigate
}

const sortByByColumnId = {
  username: 'username',
  email: 'email',
  fullName: 'full_name',
} as const

export function useUsersTableState({
  meta,
  search,
  navigate,
}: UseUsersTableStateParams) {
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({})
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
  const [sorting, setSorting] = useState<SortingState>(() =>
    search.sort_by && search.sort_order
      ? [
          {
            id: search.sort_by === 'full_name' ? 'fullName' : search.sort_by,
            desc: search.sort_order === 'desc',
          },
        ]
      : []
  )
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>(() => {
    const filters: ColumnFiltersState = []
    if (search.search) filters.push({ id: 'username', value: search.search })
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
        ...(prev as Record<string, unknown>),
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
        ...(prev as Record<string, unknown>),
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
          ...(prev as Record<string, unknown>),
          page: pageCount === 1 ? undefined : pageCount,
        }),
      })
    }
  }, [meta?.total_pages, navigate, search.page])

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      const usernameFilter = columnFilters.find((f) => f.id === 'username')
      const statusFilter = columnFilters.find((f) => f.id === 'status')
      const statusValues = Array.isArray(statusFilter?.value)
        ? statusFilter.value
        : []

      navigate({
        replace: true,
        search: (prev) => ({
          ...(prev as Record<string, unknown>),
          page: undefined,
          search:
            typeof usernameFilter?.value === 'string' &&
            usernameFilter.value.trim()
              ? usernameFilter.value.trim()
              : undefined,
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
    state: {
      sorting,
      pagination,
      rowSelection,
      columnFilters,
      columnVisibility,
    },
    onStateChange: {
      onPaginationChange,
      onColumnFiltersChange,
      onRowSelectionChange: setRowSelection,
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
