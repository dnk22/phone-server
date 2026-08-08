import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft, Pencil } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { MenuGroupDetail } from '../components/menu-group-detail'
import { MenuGroupPageHeader } from '../components/menu-group-page-header'
import { useMenuGroup } from '../hooks/use-menu-group'

const route = getRouteApi('/_authenticated/cms/_system/menu-groups/$groupCode')
export function MenuGroupDetailPage() {
  const { groupCode } = route.useParams()
  const navigate = useNavigate()
  const query = useMenuGroup(groupCode)
  const group = query.data
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <MenuGroupPageHeader
        title={group?.group_name ?? 'Chi tiết nhóm menu'}
        description='Xem thông tin nhóm menu.'
        actions={
          <div className='flex gap-2'>
            <Button
              variant='outline'
              onClick={() => navigate({ to: '/cms/menu-groups', search: {} })}
            >
              <ArrowLeft size={18} />
              Quay lại
            </Button>
            <Button
              disabled={!group}
              onClick={() =>
                navigate({
                  to: '/cms/menu-groups/$groupCode/edit',
                  params: { groupCode },
                })
              }
            >
              <Pencil size={18} />
              Sửa
            </Button>
          </div>
        }
      />
      {query.isLoading ? <Skeleton className='h-64 w-full' /> : null}
      {group ? <MenuGroupDetail group={group} /> : null}
      {!query.isLoading && !group ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {query.error
              ? getApiErrorMessage(query.error)
              : 'Không tìm thấy nhóm menu.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
