import { useMemo } from 'react'
import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { PlanDetailSkeleton } from '../components/plan-detail-skeleton'
import { PlanForm } from '../components/plan-form'
import { PlanPageHeader } from '../components/plan-page-header'
import { usePlan } from '../hooks/use-plan'
import { useReplacePlanPermissions } from '../hooks/use-replace-plan-permissions'
import { useUpdatePlan } from '../hooks/use-update-plan'
import {
  getPlanMetadataChanges,
  permissionCodesChanged,
  planToFormValues,
} from '../utils/plan-utils'

const route = getRouteApi('/_authenticated/cms/_system/plans/$planId/edit')
export function PlanEditPage() {
  const { planId } = route.useParams()
  const navigate = useNavigate()
  const planQuery = usePlan(planId)
  const plan = planQuery.data
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const updatePlan = useUpdatePlan()
  const replacePermissions = useReplacePlanPermissions()
  const initialValues = useMemo(
    () => (plan ? planToFormValues(plan) : null),
    [plan]
  )
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PlanPageHeader
        title='Sửa gói'
        description='Cập nhật metadata và quyền của gói.'
      />
      {planQuery.isLoading ? <PlanDetailSkeleton /> : null}
      {initialValues ? (
        <PlanForm
          mode='edit'
          initialValues={initialValues}
          products={productsQuery.data?.items ?? []}
          isProductsLoading={productsQuery.isLoading}
          isProductsError={productsQuery.isError}
          isSubmitting={updatePlan.isPending || replacePermissions.isPending}
          onCancel={() =>
            navigate({ to: '/cms/plans/$planId', params: { planId } })
          }
          onSubmit={async (values) => {
            const metadataChanges = getPlanMetadataChanges(
              initialValues,
              values
            )
            const metadataChanged = Object.keys(metadataChanges).length > 0
            const permissionsChanged = permissionCodesChanged(
              initialValues.permission_codes,
              values.permission_codes
            )
            if (metadataChanged)
              await updatePlan.mutateAsync({ planId, payload: metadataChanges })
            if (permissionsChanged)
              await replacePermissions.mutateAsync({
                planId,
                permissionCodes: values.permission_codes,
              })
            if (metadataChanged || permissionsChanged)
              toast.success(`Đã cập nhật gói ${values.name}.`)
            await navigate({ to: '/cms/plans/$planId', params: { planId } })
          }}
        />
      ) : null}
      {!planQuery.isLoading && !plan ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {planQuery.error
              ? getApiErrorMessage(planQuery.error)
              : 'Không tìm thấy gói.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
