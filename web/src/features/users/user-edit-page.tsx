import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { UserProfilePage } from './components/profile'
import { useToggleUserStatus } from './hooks/use-toggle-user-status'
import { useUpdateUser } from './hooks/use-update-user'
import { useUserDetail } from './hooks/use-user-detail'
import { useUserSubscriptions } from './hooks/use-user-subscriptions'
import { updateFormValuesToRequest } from './utils/user-form-mappers'

const route = getRouteApi('/_authenticated/cms/_system/users/$userId/edit')

export function UserEditPage() {
  const { userId } = route.useParams()
  const navigate = useNavigate()
  const userQuery = useUserDetail(userId)
  const subscriptionsQuery = useUserSubscriptions(userId)
  const toggleStatus = useToggleUserStatus()
  const updateUser = useUpdateUser()
  const user = userQuery.data

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <UserProfilePage
        mode='edit'
        user={user}
        loadError={userQuery.error}
        subscriptions={subscriptionsQuery.data?.items ?? []}
        isLoading={userQuery.isLoading}
        isProductsLoading={subscriptionsQuery.isLoading}
        isProductsError={subscriptionsQuery.isError}
        isSubmitting={updateUser.isPending || toggleStatus.isPending}
        onCancel={() =>
          navigate({
            to: '/cms/users/$userId',
            params: { userId },
          })
        }
        onSubmit={async (values) => {
          const updated = await updateUser.mutateAsync({
            userId,
            payload: updateFormValuesToRequest(values),
          })
          if (user && user.is_active !== values.is_active) {
            await toggleStatus.mutateAsync({
              userId,
              isActive: user.is_active,
            })
          }
          navigate({
            to: '/cms/users/$userId',
            params: { userId: updated.id },
          })
        }}
      />
    </Main>
  )
}
