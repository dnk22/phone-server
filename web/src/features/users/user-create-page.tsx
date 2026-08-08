import { useNavigate } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { UserProfilePage } from './components/profile'
import { useCreateUser } from './hooks/use-create-user'
import { createFormValuesToRequest } from './utils/user-form-mappers'

export function UserCreatePage() {
  const navigate = useNavigate()
  const createUser = useCreateUser()

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <UserProfilePage
        mode='create'
        isSubmitting={createUser.isPending}
        onCancel={() => navigate({ to: '/cms/users', search: {} })}
        onSubmit={async (values) => {
          const user = await createUser.mutateAsync(
            createFormValuesToRequest(values)
          )
          navigate({
            to: '/cms/users/$userId',
            params: { userId: user.id },
          })
        }}
      />
    </Main>
  )
}
