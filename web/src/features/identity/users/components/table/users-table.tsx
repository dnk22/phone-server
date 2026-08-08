import { DataTable } from '@/components/data-table'
import { type PageMeta, type UserListItem } from '../../api/users.types'
import { useUsersTableState } from '../../hooks/use-users-table-state'
import { type UsersSearch } from '../../schemas/user-filters.schema'
import { usersColumns as columns } from './users-columns'

type DataTableProps = {
  data: UserListItem[]
  meta?: PageMeta
  search: UsersSearch
  navigate: (opts: {
    search: Record<string, unknown> | ((prev: Record<string, unknown>) => Record<string, unknown>)
    replace?: boolean
  }) => void
  isLoading?: boolean
  isError?: boolean
}

export function UsersTable({
  data,
  meta,
  search,
  navigate,
  isLoading = false,
  isError = false,
}: DataTableProps) {
  const { state, onStateChange, paginationConfig } = useUsersTableState({
    meta,
    search,
    navigate,
  })

  return (
    <DataTable
      data={data}
      columns={columns}
      state={state}
      onStateChange={onStateChange}
      tableOptions={{
        enableRowSelection: true,
        manualFiltering: true,
        manualSorting: true,
      }}
      toolbar={{
        searchPlaceholder: 'Filter users...',
        searchKey: 'username',
        filters: [
          {
            columnId: 'status',
            title: 'Status',
            options: [
              { label: 'Active', value: 'active' },
              { label: 'Inactive', value: 'inactive' },
            ],
          },
        ],
      }}
      pagination={paginationConfig}
      bulkActions={{ entityName: 'user' }}
      isLoading={isLoading}
      isError={isError}
      loadingMessage='Loading...'
      errorMessage='Unable to load users.'
      emptyMessage='No results.'
    />
  )
}
