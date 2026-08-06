import { type UserProductSubscription } from '../../../../api/users.types'
import { userProductsColumns } from './user-products-table.columns'

export function useUserProductsTable() {
  return {
    columns: userProductsColumns,
    getRowId: (row: UserProductSubscription) => row.id,
  }
}
