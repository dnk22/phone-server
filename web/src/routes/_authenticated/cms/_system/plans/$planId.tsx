import { createFileRoute } from '@tanstack/react-router'
import { PlanRoutePage } from '@/features/plans/pages/plan-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/plans/$planId'
)({
  component: PlanRoutePage,
})
