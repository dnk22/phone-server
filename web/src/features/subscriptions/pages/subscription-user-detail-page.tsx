import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { SubscriptionDetailSkeleton } from '../components/subscription-detail-skeleton'
import { SubscriptionPageHeader } from '../components/subscription-page-header'
import { SubscriptionUserSummaryCard } from '../components/subscription-user-summary'
import { UserSubscriptionsTable } from '../components/user-subscriptions-table'
import { useUserSubscriptions } from '../hooks/use-user-subscriptions'

const route = getRouteApi(
  '/_authenticated/cms/_system/subscriptions/users/$userId'
)

export function SubscriptionUserDetailPage() {
  const { userId } = route.useParams()
  const navigate = useNavigate()
  const query = useUserSubscriptions(userId)
  const detail = query.data
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <SubscriptionPageHeader
        title={
          detail?.user.full_name ??
          detail?.user.username ??
          'Chi tiết subscription'
        }
        description='Xem toàn bộ subscription và can thiệp lifecycle khi cần.'
        actions={
          <Button
            variant='outline'
            onClick={() => navigate({ to: '/cms/subscriptions', search: {} })}
          >
            <ArrowLeft size={18} />
            Quay lại
          </Button>
        }
      />
      {query.isLoading ? <SubscriptionDetailSkeleton /> : null}
      {detail ? (
        <>
          <SubscriptionUserSummaryCard user={detail.user} />
          <Card className='border-none shadow-none'>
            <CardContent className='pt-6'>
              <UserSubscriptionsTable
                data={detail.subscriptions}
                userId={userId}
              />
            </CardContent>
          </Card>
        </>
      ) : null}
      {!query.isLoading && !detail ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {query.error
              ? getApiErrorMessage(query.error)
              : 'Không tìm thấy người dùng.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
