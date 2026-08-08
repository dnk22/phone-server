import { useNavigate } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { MenuGroupForm } from '../components/menu-group-form'
import { MenuGroupPageHeader } from '../components/menu-group-page-header'
import { useCreateMenuGroup } from '../hooks/use-menu-group-mutations'
import { emptyMenuGroupFormValues } from '../utils/menu-group-utils'

export function MenuGroupCreatePage() {
  const navigate = useNavigate()
  const mutation = useCreateMenuGroup()
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuGroupPageHeader
        title='Tạo nhóm menu'
        description='Thêm nhóm mới cho Menu Management.'
      />
      <MenuGroupForm
        mode='create'
        initialValues={emptyMenuGroupFormValues}
        isSubmitting={mutation.isPending}
        onCancel={() => navigate({ to: '/admin/menu-groups', search: {} })}
        onSubmit={async (values) => {
          const group = await mutation.mutateAsync({
            group_code: values.group_code.trim().toLowerCase(),
            group_name: values.group_name.trim(),
          })
          await navigate({
            to: '/admin/menu-groups/$groupCode',
            params: { groupCode: group.group_code },
          })
        }}
      />
    </Main>
  )
}
