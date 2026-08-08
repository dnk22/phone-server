import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { handleServerError } from '@/lib/handle-server-error'
import { Main } from '@/components/layout/Main'
import { useAuthStore } from '@/features/auth'
import { UserProfilePage } from './components/profile'
import { useToggleUserStatus } from './hooks/use-toggle-user-status'
import { useUserDetail } from './hooks/use-user-detail'
import { useUserSubscriptions } from './hooks/use-user-subscriptions'

const route = getRouteApi('/_authenticated/cms/_system/users/$userId')

export function UserDetailPage() {
  const { userId } = route.useParams()
  const navigate = useNavigate()
  const currentUser = useAuthStore((state) => state.user)
  const userQuery = useUserDetail(userId)
  const subscriptionsQuery = useUserSubscriptions(userId)
  const toggleStatus = useToggleUserStatus()
  const user = userQuery.data
  const isSelf = currentUser?.id === userId

  async function handleToggleStatus() {
    if (!user || (isSelf && user.is_active)) return

    try {
      await toggleStatus.mutateAsync({
        userId,
        isActive: user.is_active,
      })
    } catch (error) {
      handleServerError(error)
    }
  }

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <UserProfilePage
        mode='view'
        user={user}
        loadError={userQuery.error}
        subscriptions={subscriptionsQuery.data?.items ?? []}
        isLoading={userQuery.isLoading}
        isProductsLoading={subscriptionsQuery.isLoading}
        isProductsError={subscriptionsQuery.isError}
        isStatusPending={toggleStatus.isPending}
        isSelf={isSelf}
        onBack={() => navigate({ to: '/cms/users', search: {} })}
        onEdit={() =>
          navigate({
            to: '/cms/users/$userId/edit',
            params: { userId },
          })
        }
        onToggleStatus={handleToggleStatus}
      />
    </Main>
  )
}
