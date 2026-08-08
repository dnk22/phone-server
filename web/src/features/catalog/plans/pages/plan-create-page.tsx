import { useMemo } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { toast } from 'sonner'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { PlanForm } from '../components/plan-form'
import { PlanPageHeader } from '../components/plan-page-header'
import { useCreatePlan } from '../hooks/use-create-plan'
import { useReplacePlanPermissions } from '../hooks/use-replace-plan-permissions'
import {
  emptyPlanFormValues,
  formValuesToCreatePlan,
} from '../utils/plan-utils'

export function PlanCreatePage() {
  const navigate = useNavigate()
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const createPlan = useCreatePlan()
  const replacePermissions = useReplacePlanPermissions()
  const initialValues = useMemo(() => emptyPlanFormValues, [])
  const isSubmitting = createPlan.isPending || replacePermissions.isPending

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PlanPageHeader
        title='Tạo gói'
        description='Tạo gói và gán quyền trong cùng một lần lưu.'
      />
      <PlanForm
        mode='create'
        initialValues={initialValues}
        products={productsQuery.data?.items ?? []}
        isProductsLoading={productsQuery.isLoading}
        isProductsError={productsQuery.isError}
        isSubmitting={isSubmitting}
        onCancel={() => navigate({ to: '/cms/plans', search: {} })}
        onSubmit={async (values) => {
          const plan = await createPlan.mutateAsync(
            formValuesToCreatePlan(values)
          )
          if (values.permission_codes.length) {
            try {
              await replacePermissions.mutateAsync({
                planId: plan.id,
                permissionCodes: values.permission_codes,
              })
            } catch (error) {
              await navigate({
                to: '/cms/plans/$planId/edit',
                params: { planId: plan.id },
              })
              throw error
            }
          }
          toast.success(`Đã tạo gói ${plan.name}.`)
          await navigate({
            to: '/cms/plans/$planId',
            params: { planId: plan.id },
          })
        }}
      />
    </Main>
  )
}
