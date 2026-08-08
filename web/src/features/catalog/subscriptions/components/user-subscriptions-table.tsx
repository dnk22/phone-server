import { useMemo } from 'react'
import { DataTable } from '@/components/data-table'
import { type UserSubscription } from '../types/subscription.types'
import { getUserSubscriptionsColumns } from './user-subscriptions-columns'

export function UserSubscriptionsTable({
  data,
  userId,
  isLoading,
  isError,
}: {
  data: UserSubscription[]
  userId: string
  isLoading?: boolean
  isError?: boolean
}) {
  const columns = useMemo(() => getUserSubscriptionsColumns(userId), [userId])
  return (
    <DataTable
      data={data}
      columns={columns}
      toolbar={{ enabled: false }}
      pagination={{ enabled: false }}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      loadingSkeletonRows={5}
      emptyMessage='Người dùng chưa có subscription.'
      errorMessage='Không thể tải subscription của người dùng.'
    />
  )
}
