import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/products/hooks/use-products'
import { PermissionDetailSkeleton } from '../components/permission-detail-skeleton'
import { PermissionForm } from '../components/permission-form'
import { PermissionPageHeader } from '../components/permission-page-header'
import { usePermission } from '../hooks/use-permission'
import { useUpdatePermission } from '../hooks/use-update-permission'
import { formValuesToUpdatePermission } from '../utils/permission-utils'

const route = getRouteApi(
  '/_authenticated/admin/permissions/$permissionId/edit'
)

export function PermissionEditPage() {
  const { permissionId } = route.useParams()
  const navigate = useNavigate()
  const permissionQuery = usePermission(permissionId)
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const updatePermission = useUpdatePermission()
  const permission = permissionQuery.data

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PermissionPageHeader
        title='Sửa quyền'
        description='Cập nhật metadata của quyền.'
      />

      {permissionQuery.isLoading ? <PermissionDetailSkeleton /> : null}
      {!permissionQuery.isLoading && permission ? (
        <PermissionForm
          permission={permission}
          products={productsQuery.data?.items ?? []}
          isProductsLoading={productsQuery.isLoading}
          isProductsError={productsQuery.isError}
          isSubmitting={updatePermission.isPending}
          onCancel={() =>
            navigate({
              to: '/admin/permissions/$permissionId',
              params: { permissionId },
            })
          }
          onSubmit={async (values) => {
            const updated = await updatePermission.mutateAsync({
              permissionId,
              payload: formValuesToUpdatePermission(values),
            })
            await navigate({
              to: '/admin/permissions/$permissionId',
              params: { permissionId: updated.id },
            })
          }}
        />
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
