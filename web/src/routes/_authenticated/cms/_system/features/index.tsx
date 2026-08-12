import { createFileRoute } from '@tanstack/react-router'
import { FeatureListPage } from '@/features/catalog/features'
import { featureFiltersSchema } from '@/features/catalog/features/schemas/feature-filters-schema'

export const Route = createFileRoute('/_authenticated/cms/_system/features/')({
  validateSearch: featureFiltersSchema,
  staticData: { menuCode: 'admin.features' },
  component: FeatureListPage,
})
