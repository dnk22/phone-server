import { createFileRoute } from '@tanstack/react-router'
import { FeatureRoutePage } from '@/features/features/pages/feature-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/features/$featureCode'
)({
  component: FeatureRoutePage,
})
