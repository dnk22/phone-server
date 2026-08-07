import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft, Pencil } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { PermissionDetail } from '../components/permission-detail'
import { PermissionDetailSkeleton } from '../components/permission-detail-skeleton'
import { PermissionPageHeader } from '../components/permission-page-header'
import { usePermission } from '../hooks/use-permission'

const route = getRouteApi('/_authenticated/admin/permissions/$permissionId')

export function PermissionDetailPage() {
  const { permissionId } = route.useParams()
  const navigate = useNavigate()
  const permissionQuery = usePermission(permissionId)
  const permission = permissionQuery.data

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PermissionPageHeader
        title={permission?.name ?? 'Chi tiết quyền'}
        description='Xem thông tin quyền và sản phẩm sở hữu.'
        actions={
          <div className='flex gap-2'>
            <Button
              variant='outline'
              onClick={() => navigate({ to: '/admin/permissions', search: {} })}
            >
              <ArrowLeft size={18} />
              Quay lại
            </Button>
            <Button
              disabled={!permission}
              onClick={() =>
                navigate({
                  to: '/admin/permissions/$permissionId/edit',
                  params: { permissionId },
                })
              }
            >
              <Pencil size={18} />
              Sửa quyền
            </Button>
          </div>
        }
      />

      {permissionQuery.isLoading ? <PermissionDetailSkeleton /> : null}
      {!permissionQuery.isLoading && permission ? (
        <PermissionDetail permission={permission} />
      ) : null}
      {!permissionQuery.isLoading && !permission ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {permissionQuery.error
              ? getApiErrorMessage(permissionQuery.error)
              : 'Không tìm thấy quyền.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
