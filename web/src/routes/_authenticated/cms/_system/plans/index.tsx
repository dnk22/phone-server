import { createFileRoute } from '@tanstack/react-router'
import { PlanListPage } from '@/features/plans'
import { planFiltersSchema } from '@/features/plans/schemas/plan-filters-schema'

export const Route = createFileRoute('/_authenticated/cms/_system/plans/')({
  validateSearch: planFiltersSchema,
  component: PlanListPage,
})
