import { Link, getRouteApi } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { PlanPageHeader } from '../components/plan-page-header'
import { PlanTable } from '../components/plan-table'
import { usePlans } from '../hooks/use-plans'
import { toListPlansParams } from '../utils/plan-utils'

const route = getRouteApi('/_authenticated/cms/_system/plans/')

export function PlanListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const plansQuery = usePlans(toListPlansParams(search))
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const productOptions = (productsQuery.data?.items ?? []).map((product) => ({
    label: product.name,
    value: product.code,
  }))
  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <PlanPageHeader
        title='Danh sách gói'
        description='Quản lý gói và các quyền được cấp.'
        actions={
          <Button asChild>
            <Link to='/cms/plans/new'>
              <Plus size={18} />
              Tạo gói
            </Link>
          </Button>
        }
      />
      <PlanTable
        data={plansQuery.data?.items ?? []}
        meta={plansQuery.data?.meta}
        search={search}
        navigate={navigate}
        productOptions={productOptions}
        isLoading={plansQuery.isLoading}
        isError={plansQuery.isError}
      />
    </Main>
  )
}
