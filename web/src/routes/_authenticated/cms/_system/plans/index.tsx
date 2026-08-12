import { createFileRoute } from '@tanstack/react-router'
import { PlanListPage } from '@/features/catalog/plans'
import { planFiltersSchema } from '@/features/catalog/plans/schemas/plan-filters-schema'

export const Route = createFileRoute('/_authenticated/cms/_system/plans/')({
  validateSearch: planFiltersSchema,
  staticData: { menuCode: 'admin.plans' },
  component: PlanListPage,
})
