import { createFileRoute } from '@tanstack/react-router'
import { FeatureEditPage } from '@/features/catalog/features/pages/feature-edit-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/features/$featureCode/edit'
)({
  component: FeatureEditPage,
})
