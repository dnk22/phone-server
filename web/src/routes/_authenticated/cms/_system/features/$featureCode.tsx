import { createFileRoute } from '@tanstack/react-router'
import { FeatureRoutePage } from '@/features/catalog/features/pages/feature-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/features/$featureCode'
)({
  component: FeatureRoutePage,
})
