import { useMemo } from 'react'
import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { useMenuGroups } from '@/features/navigation-management/menu-groups/hooks/use-menu-groups'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { MenuForm } from '../components/menu-form'
import { MenuPageHeader } from '../components/menu-page-header'
import { useMenu } from '../hooks/use-menu'
import { useUpdateMenu } from '../hooks/use-menu-mutations'
import { useRootMenus } from '../hooks/use-menus'
import { getMenuChanges, menuToFormValues } from '../utils/menu-utils'

const route = getRouteApi('/_authenticated/cms/_system/menus/$menuId/edit')
export function MenuEditPage() {
  const { menuId } = route.useParams()
  const navigate = useNavigate()
  const query = useMenu(menuId)
  const mutation = useUpdateMenu()
  const groups = useMenuGroups({ page: 1, page_size: 100 })
  const products = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const roots = useRootMenus()
  const menu = query.data
  const initialValues = useMemo(
    () => (menu ? menuToFormValues(menu) : null),
    [menu]
  )
  const loading =
    query.isLoading || groups.isLoading || products.isLoading || roots.isLoading
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuPageHeader
        title='Sửa menu'
        description='Code được giữ cố định sau khi tạo.'
      />
      {loading && !initialValues ? <Skeleton className='h-96 w-full' /> : null}
      {initialValues ? (
        <MenuForm
          mode='edit'
          menuId={menuId}
          disableParent={Boolean(menu?.child_count)}
          initialValues={initialValues}
          groups={groups.data?.items ?? []}
          products={products.data?.items ?? []}
          rootMenus={roots.data?.items ?? []}
          isOptionsLoading={
            groups.isLoading || products.isLoading || roots.isLoading
          }
          isSubmitting={mutation.isPending}
          onCancel={() =>
            navigate({ to: '/cms/menus/$menuId', params: { menuId } })
          }
          onSubmit={async (values) => {
            const payload = getMenuChanges(initialValues, values)
            if (Object.keys(payload).length)
              await mutation.mutateAsync({ menuId, payload })
            await navigate({ to: '/cms/menus/$menuId', params: { menuId } })
          }}
        />
      ) : null}
      {!query.isLoading && !menu ? (
        <Card className='rounded-none'>
          <CardContent>{getApiErrorMessage(query.error)}</CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
