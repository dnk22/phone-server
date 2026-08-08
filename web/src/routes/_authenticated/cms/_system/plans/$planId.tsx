import { createFileRoute } from '@tanstack/react-router'
import { PlanRoutePage } from '@/features/catalog/plans/pages/plan-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/plans/$planId'
)({
  component: PlanRoutePage,
})
