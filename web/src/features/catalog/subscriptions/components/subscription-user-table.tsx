import { DataTable } from '@/components/data-table'
import { useSubscriptionUsersTable } from '../hooks/use-subscription-users-table'
import { type SubscriptionFilters } from '../schemas/subscription-filters-schema'
import {
  type PageMeta,
  type SubscriptionUserListItem,
} from '../types/subscription.types'
import { subscriptionUserColumns } from './subscription-user-columns'

type Props = {
  data: SubscriptionUserListItem[]
  meta?: PageMeta
  search: SubscriptionFilters
  navigate: (opts: {
    search:
      | Record<string, unknown>
      | ((prev: Record<string, unknown>) => Record<string, unknown>)
    replace?: boolean
  }) => void
  isLoading?: boolean
  isError?: boolean
}

export function SubscriptionUserTable({
  data,
  meta,
  search,
  navigate,
  isLoading,
  isError,
}: Props) {
  const table = useSubscriptionUsersTable({ meta, search, navigate })
  return (
    <DataTable
      data={data}
      columns={subscriptionUserColumns}
      state={table.state}
      onStateChange={table.onStateChange}
      tableOptions={{ manualFiltering: true, manualSorting: true }}
      toolbar={{
        searchKey: 'user',
        searchPlaceholder: 'Tìm theo tên, username hoặc email...',
      }}
      pagination={table.pagination}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      emptyMessage='Chưa có người dùng nào có subscription.'
      errorMessage='Không thể tải danh sách subscription.'
    />
  )
}
