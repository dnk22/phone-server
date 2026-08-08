import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft, Pencil } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { MenuDetail } from '../components/menu-detail'
import { MenuPageHeader } from '../components/menu-page-header'
import { useMenu } from '../hooks/use-menu'

const route = getRouteApi('/_authenticated/cms/_system/menus/$menuId')
export function MenuDetailPage() {
  const { menuId } = route.useParams()
  const navigate = useNavigate()
  const query = useMenu(menuId)
  const menu = query.data
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuPageHeader
        title={menu?.name ?? 'Chi tiết menu'}
        description='Xem cấu hình và quan hệ của menu.'
        actions={
          <div className='flex gap-2'>
            <Button
              variant='outline'
              onClick={() => navigate({ to: '/cms/menus', search: {} })}
            >
              <ArrowLeft size={18} />
              Quay lại
            </Button>
            <Button
              disabled={!menu}
              onClick={() =>
                navigate({
                  to: '/cms/menus/$menuId/edit',
                  params: { menuId },
                })
              }
            >
              <Pencil size={18} />
              Sửa
            </Button>
          </div>
        }
      />
      {query.isLoading ? <Skeleton className='h-96 w-full' /> : null}
      {menu ? <MenuDetail menu={menu} /> : null}
      {!query.isLoading && !menu ? (
        <Card className='rounded-none'>
          <CardContent>
            {query.error
              ? getApiErrorMessage(query.error)
              : 'Không tìm thấy menu.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
