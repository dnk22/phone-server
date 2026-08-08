import { createFileRoute } from '@tanstack/react-router'
import { PlanCreatePage } from '@/features/catalog/plans'

export const Route = createFileRoute('/_authenticated/cms/_system/plans/new')({
  component: PlanCreatePage,
})
