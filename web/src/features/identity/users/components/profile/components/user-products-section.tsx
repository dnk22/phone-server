import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { type UserProductSubscription } from '../../../api/users.types'
import { UserProductsTable } from './products'

type UserProductsSectionProps = {
  subscriptions: UserProductSubscription[]
  isLoading?: boolean
  isError?: boolean
}

export function UserProductsSection({
  subscriptions,
  isLoading,
  isError,
}: UserProductsSectionProps) {
  return (
    <Card className='border-none'>
      <CardHeader>
        <CardTitle>Sản phẩm đang sử dụng</CardTitle>
      </CardHeader>
      <CardContent>
        <UserProductsTable
          subscriptions={subscriptions}
          isLoading={isLoading}
          isError={isError}
        />
      </CardContent>
    </Card>
  )
}
