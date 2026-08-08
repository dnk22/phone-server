import { createFileRoute } from '@tanstack/react-router'
import { PlanEditPage } from '@/features/catalog/plans/pages/plan-edit-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/plans/$planId/edit'
)({ component: PlanEditPage })
