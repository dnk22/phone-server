import { createFileRoute } from '@tanstack/react-router'
import { PlanCreatePage } from '@/features/plans'

export const Route = createFileRoute('/_authenticated/admin/plans/new')({
  component: PlanCreatePage,
})
