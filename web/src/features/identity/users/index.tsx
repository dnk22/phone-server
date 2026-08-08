import { getRouteApi } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { UsersTable } from './components/table/users-table'
import { UsersPrimaryButtons } from './components/users-primary-buttons'
import { useUsers } from './hooks/use-users'
import { toListUsersParams } from './utils/user-query-params'

const route = getRouteApi('/_authenticated/cms/_system/users/')

export function Users() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const params = toListUsersParams(search)
  const usersQuery = useUsers(params)
  const data = usersQuery.data?.items ?? []
  const meta = usersQuery.data?.meta

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <div className='flex flex-wrap items-end justify-between gap-2'>
        <div>
          <h2 className='text-2xl font-bold tracking-tight'>User List</h2>
          <p className='text-muted-foreground'>
            Manage your users and their roles here.
          </p>
        </div>
        <UsersPrimaryButtons />
      </div>
      <UsersTable
        data={data}
        meta={meta}
        search={search}
        navigate={navigate}
        isLoading={usersQuery.isLoading}
        isError={usersQuery.isError}
      />
    </Main>
  )
}
