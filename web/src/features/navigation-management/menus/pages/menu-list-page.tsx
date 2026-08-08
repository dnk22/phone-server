import { Link, getRouteApi } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Main } from '@/components/layout/Main'
import { useMenuGroups } from '@/features/navigation-management/menu-groups/hooks/use-menu-groups'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { MenuPageHeader } from '../components/menu-page-header'
import { MenuTable } from '../components/menu-table'
import { useMenus } from '../hooks/use-menus'
import { toListMenusParams } from '../utils/menu-utils'

const route = getRouteApi('/_authenticated/cms/_system/menus/')
export function MenuListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const query = useMenus(toListMenusParams(search))
  const groups = useMenuGroups({ page: 1, page_size: 100 })
  const products = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuPageHeader
        title='Danh sách menu'
        description='Quản lý nhóm, cấp cha con và liên kết catalog của menu.'
        actions={
          <Button asChild>
            <Link to='/cms/menus/new'>
              <Plus size={18} />
              Tạo menu
            </Link>
          </Button>
        }
      />
      <MenuTable
        data={query.data?.items ?? []}
        meta={query.data?.meta}
        search={search}
        navigate={navigate}
        groupOptions={(groups.data?.items ?? []).map((group) => ({
          label: group.group_name,
          value: group.group_code,
        }))}
        productOptions={(products.data?.items ?? []).map((product) => ({
          label: product.name,
          value: product.code,
        }))}
        isLoading={query.isLoading}
        isError={query.isError}
      />
    </Main>
  )
}
