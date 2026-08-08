import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft, Pencil } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { PlanDetail } from '../components/plan-detail'
import { PlanDetailSkeleton } from '../components/plan-detail-skeleton'
import { PlanPageHeader } from '../components/plan-page-header'
import { usePlan } from '../hooks/use-plan'
import { useProductPermissions } from '../hooks/use-product-permissions'

const route = getRouteApi('/_authenticated/cms/_system/plans/$planId')
export function PlanDetailPage() {
  const { planId } = route.useParams()
  const navigate = useNavigate()
  const planQuery = usePlan(planId)
  const plan = planQuery.data
  const permissionsQuery = useProductPermissions(plan?.product_code ?? '')
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const productName = productsQuery.data?.items.find(
    (product) => product.code === plan?.product_code
  )?.name
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PlanPageHeader
        title={plan?.name ?? 'Chi tiết gói'}
        description='Xem metadata và quyền đã gán.'
        actions={
          <div className='flex gap-2'>
            <Button
              variant='outline'
              onClick={() => navigate({ to: '/cms/plans', search: {} })}
            >
              <ArrowLeft size={18} />
              Quay lại
            </Button>
            <Button
              disabled={!plan}
              onClick={() =>
                navigate({
                  to: '/cms/plans/$planId/edit',
                  params: { planId },
                })
              }
            >
              <Pencil size={18} />
              Sửa gói
            </Button>
          </div>
        }
      />
      {planQuery.isLoading ? <PlanDetailSkeleton /> : null}
      {!planQuery.isLoading && plan ? (
        <PlanDetail
          plan={plan}
          productName={productName}
          permissions={permissionsQuery.data?.items ?? []}
          isPermissionsLoading={permissionsQuery.isLoading}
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
