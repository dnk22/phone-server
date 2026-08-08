import { getRouteApi } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { SubscriptionPageHeader } from '../components/subscription-page-header'
import { SubscriptionUserTable } from '../components/subscription-user-table'
import { useSubscriptionUsers } from '../hooks/use-subscription-users'
import { toListSubscriptionUsersParams } from '../utils/subscription-utils'

const route = getRouteApi('/_authenticated/cms/_system/subscriptions/')

export function SubscriptionListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const query = useSubscriptionUsers(toListSubscriptionUsersParams(search))
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <SubscriptionPageHeader
        title='Subscription'
        description='Theo dõi subscription theo từng người dùng.'
      />
      <SubscriptionUserTable
        data={query.data?.items ?? []}
        meta={query.data?.meta}
        search={search}
        navigate={navigate}
        isLoading={query.isLoading}
        isError={query.isError}
      />
    </Main>
  )
}
