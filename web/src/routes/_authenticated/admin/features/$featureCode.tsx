import { createFileRoute } from '@tanstack/react-router'
import { FeatureRoutePage } from '@/features/features/pages/feature-route-page'

export const Route = createFileRoute(
  '/_authenticated/admin/features/$featureCode'
)({
  component: FeatureRoutePage,
})
