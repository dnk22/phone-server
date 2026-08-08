import { useNavigate } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { useMenuGroups } from '@/features/navigation-management/menu-groups/hooks/use-menu-groups'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { MenuForm } from '../components/menu-form'
import { MenuPageHeader } from '../components/menu-page-header'
import { useCreateMenu } from '../hooks/use-menu-mutations'
import { useRootMenus } from '../hooks/use-menus'
import {
  emptyMenuFormValues,
  formValuesToCreateMenu,
} from '../utils/menu-utils'

export function MenuCreatePage() {
  const navigate = useNavigate()
  const mutation = useCreateMenu()
  const groups = useMenuGroups({ page: 1, page_size: 100 })
  const products = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const roots = useRootMenus()
  const loading = groups.isLoading || products.isLoading || roots.isLoading
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuPageHeader
        title='Tạo menu'
        description='Tạo menu cấp cao nhất hoặc menu con.'
      />
      <MenuForm
        mode='create'
        initialValues={emptyMenuFormValues}
        groups={groups.data?.items ?? []}
        products={products.data?.items ?? []}
        rootMenus={roots.data?.items ?? []}
        isOptionsLoading={loading}
        isSubmitting={mutation.isPending}
        onCancel={() => navigate({ to: '/cms/menus', search: {} })}
        onSubmit={async (values) => {
          const menu = await mutation.mutateAsync(
            formValuesToCreateMenu(values)
          )
          await navigate({
            to: '/cms/menus/$menuId',
            params: { menuId: menu.id },
          })
        }}
      />
    </Main>
  )
}
