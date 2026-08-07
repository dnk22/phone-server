import { getRouteApi } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/products/hooks/use-products'
import { PermissionPageHeader } from '../components/permission-page-header'
import { PermissionTable } from '../components/permission-table'
import { usePermissions } from '../hooks/use-permissions'
import { toListPermissionsParams } from '../utils/permission-utils'

const route = getRouteApi('/_authenticated/admin/permissions/')

export function PermissionListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const permissionsQuery = usePermissions(toListPermissionsParams(search))
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const productOptions = (productsQuery.data?.items ?? []).map((product) => ({
    value: product.id,
    label: `${product.name} (${product.code})`,
  }))

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PermissionPageHeader
        title='Danh sách quyền'
        description='Quản lý metadata quyền của các sản phẩm.'
      />
      <PermissionTable
        data={permissionsQuery.data?.items ?? []}
        meta={permissionsQuery.data?.meta}
        search={search}
        productOptions={productOptions}
        navigate={navigate}
        isLoading={permissionsQuery.isLoading}
        isError={permissionsQuery.isError}
      />
    </Main>
  )
}
