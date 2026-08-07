import { createFileRoute } from '@tanstack/react-router'
import { PlanRoutePage } from '@/features/plans/pages/plan-route-page'

export const Route = createFileRoute('/_authenticated/admin/plans/$planId')({
  component: PlanRoutePage,
})
