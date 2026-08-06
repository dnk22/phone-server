import { useState } from 'react'
import {
  type ColumnFiltersState,
  type PaginationState,
  type RowSelectionState,
  type SortingState,
  type VisibilityState,
  getCoreRowModel,
  getFacetedRowModel,
  getFacetedUniqueValues,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
} from '@tanstack/react-table'
import { type DataTableProps } from '../model/types'

type UseDataTableArgs<TData, TValue> = Pick<
  DataTableProps<TData, TValue>,
  'data' | 'columns' | 'state' | 'onStateChange' | 'pagination' | 'tableOptions'
>

export function useDataTable<TData, TValue>({
  data,
  columns,
  state,
  onStateChange,
  pagination,
  tableOptions,
}: UseDataTableArgs<TData, TValue>) {
  const [internalSorting, setInternalSorting] = useState<SortingState>([])
  const [internalColumnFilters, setInternalColumnFilters] =
    useState<ColumnFiltersState>([])
  const [internalPagination, setInternalPagination] = useState<PaginationState>(
    {
      pageIndex: 0,
      pageSize: 10,
    }
  )
  const [internalRowSelection, setInternalRowSelection] =
    useState<RowSelectionState>({})
  const [internalColumnVisibility, setInternalColumnVisibility] =
    useState<VisibilityState>({})
  const [internalGlobalFilter, setInternalGlobalFilter] = useState('')

  const sorting = state?.sorting ?? internalSorting
  const columnFilters = state?.columnFilters ?? internalColumnFilters
  const paginationState = state?.pagination ?? internalPagination
  const rowSelection = state?.rowSelection ?? internalRowSelection
  const columnVisibility = state?.columnVisibility ?? internalColumnVisibility
  const globalFilter = state?.globalFilter ?? internalGlobalFilter

  // eslint-disable-next-line react-hooks/incompatible-library
  return useReactTable({
    data,
    columns,
    state: {
      sorting,
      columnFilters,
      pagination: paginationState,
      rowSelection,
      columnVisibility,
      globalFilter,
    },
    onSortingChange: onStateChange?.onSortingChange ?? setInternalSorting,
    onColumnFiltersChange:
      onStateChange?.onColumnFiltersChange ?? setInternalColumnFilters,
    onPaginationChange:
      onStateChange?.onPaginationChange ?? setInternalPagination,
    onRowSelectionChange:
      onStateChange?.onRowSelectionChange ?? setInternalRowSelection,
    onColumnVisibilityChange:
      onStateChange?.onColumnVisibilityChange ?? setInternalColumnVisibility,
    onGlobalFilterChange:
      onStateChange?.onGlobalFilterChange ?? setInternalGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFacetedRowModel: getFacetedRowModel(),
    getFacetedUniqueValues: getFacetedUniqueValues(),
    ...tableOptions,
    manualPagination: pagination?.manual ?? tableOptions?.manualPagination,
    pageCount: pagination?.pageCount ?? tableOptions?.pageCount,
  })
}
