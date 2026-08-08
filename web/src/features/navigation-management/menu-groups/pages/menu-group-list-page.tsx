import { Link, getRouteApi } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Main } from '@/components/layout/Main'
import { MenuGroupPageHeader } from '../components/menu-group-page-header'
import { MenuGroupTable } from '../components/menu-group-table'
import { useMenuGroups } from '../hooks/use-menu-groups'
import { toListMenuGroupsParams } from '../utils/menu-group-utils'

const route = getRouteApi('/_authenticated/cms/_system/menu-groups/')
export function MenuGroupListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const query = useMenuGroups(toListMenuGroupsParams(search))
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuGroupPageHeader
        title='Nhóm menu'
        description='Quản lý các nhóm trình bày menu.'
        actions={
          <Button asChild>
            <Link to='/cms/menu-groups/new'>
              <Plus size={18} />
              Tạo nhóm menu
            </Link>
          </Button>
        }
      />
      <MenuGroupTable
        data={query.data?.items ?? []}
        meta={query.data?.meta}
        search={search}
        navigate={navigate}
        isLoading={query.isLoading}
        isError={query.isError}
      />
    </Main>
  )
}
