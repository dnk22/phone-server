import { useMemo } from 'react'
import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { MenuGroupForm } from '../components/menu-group-form'
import { MenuGroupPageHeader } from '../components/menu-group-page-header'
import { useMenuGroup } from '../hooks/use-menu-group'
import { useUpdateMenuGroup } from '../hooks/use-menu-group-mutations'
import { menuGroupToFormValues } from '../utils/menu-group-utils'

const route = getRouteApi(
  '/_authenticated/cms/_system/menu-groups/$groupCode/edit'
)
export function MenuGroupEditPage() {
  const { groupCode } = route.useParams()
  const navigate = useNavigate()
  const query = useMenuGroup(groupCode)
  const mutation = useUpdateMenuGroup()
  const group = query.data
  const initialValues = useMemo(
    () => (group ? menuGroupToFormValues(group) : null),
    [group]
  )
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuGroupPageHeader
        title='Sửa nhóm menu'
        description='Mã nhóm được giữ cố định sau khi tạo.'
      />
      {query.isLoading ? <Skeleton className='h-64 w-full' /> : null}
      {initialValues ? (
        <MenuGroupForm
          mode='edit'
          initialValues={initialValues}
          isSubmitting={mutation.isPending}
          onCancel={() =>
            navigate({
              to: '/cms/menu-groups/$groupCode',
              params: { groupCode },
            })
          }
          onSubmit={async (values) => {
            if (values.group_name.trim() !== initialValues.group_name)
              await mutation.mutateAsync({
                groupCode,
                payload: { group_name: values.group_name.trim() },
              })
            await navigate({
              to: '/cms/menu-groups/$groupCode',
              params: { groupCode },
            })
          }}
        />
      ) : null}
      {!query.isLoading && !group ? (
        <Card className='rounded-none'>
          <CardContent>{getApiErrorMessage(query.error)}</CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
