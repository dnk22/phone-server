import { DataTable } from '@/components/data-table'
import { type UserProductSubscription } from '../../../../api/users.types'
import { useUserProductsTable } from './use-user-products-table'

type UserProductsTableProps = {
  subscriptions: UserProductSubscription[]
  isLoading?: boolean
  isError?: boolean
}

export function UserProductsTable({
  subscriptions,
  isLoading = false,
  isError = false,
}: UserProductsTableProps) {
  const { columns, getRowId } = useUserProductsTable()

  return (
    <DataTable
      data={subscriptions}
      columns={columns}
      tableOptions={{
        getRowId,
      }}
      toolbar={{ enabled: false }}
      pagination={{ enabled: false }}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      loadingMessage='Loading...'
      errorMessage='Unable to load products.'
      emptyMessage='Chưa sử dụng sản phẩm nào'
      className='gap-0'
      tableClassName='min-w-xl'
    />
  )
}
