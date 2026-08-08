import { createFileRoute } from '@tanstack/react-router'
import { FeatureListPage } from '@/features/features'
import { featureFiltersSchema } from '@/features/features/schemas/feature-filters-schema'

export const Route = createFileRoute('/_authenticated/admin/features/')({
  validateSearch: featureFiltersSchema,
  component: FeatureListPage,
})
