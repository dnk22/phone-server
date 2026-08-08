import { useMemo } from 'react'
import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { FeatureDetailSkeleton } from '../components/feature-detail-skeleton'
import { FeatureForm } from '../components/feature-form'
import { FeaturePageHeader } from '../components/feature-page-header'
import { useFeature } from '../hooks/use-feature'
import { useFeaturePermissions } from '../hooks/use-feature-permissions'
import { useUpdateFeature } from '../hooks/use-update-feature'
import { featureToFormValues, getFeatureChanges } from '../utils/feature-utils'

const route = getRouteApi(
  '/_authenticated/cms/_system/features/$featureCode/edit'
)

export function FeatureEditPage() {
  const { featureCode } = route.useParams()
  const navigate = useNavigate()
  const featureQuery = useFeature(featureCode)
  const permissionsQuery = useFeaturePermissions(featureCode)
  const updateFeature = useUpdateFeature()
  const feature = featureQuery.data
  const initialValues = useMemo(
    () =>
      feature && permissionsQuery.data
        ? featureToFormValues(feature, permissionsQuery.data.items)
        : null,
    [feature, permissionsQuery.data]
  )
  const isLoading = featureQuery.isLoading || permissionsQuery.isLoading

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <FeaturePageHeader
        title='Sửa tính năng'
        description='Cập nhật metadata tính năng và quyền trực thuộc.'
      />
      {isLoading ? <FeatureDetailSkeleton /> : null}
      {feature && initialValues ? (
        <FeatureForm
          feature={feature}
          initialValues={initialValues}
          isSubmitting={updateFeature.isPending}
          onCancel={() =>
            navigate({
              to: '/cms/features/$featureCode',
              params: { featureCode },
            })
          }
          onSubmit={async (values) => {
            const payload = getFeatureChanges(initialValues, values)
            if (Object.keys(payload).length) {
              await updateFeature.mutateAsync({ featureCode, payload })
            }
            await navigate({
              to: '/cms/features/$featureCode',
              params: { featureCode },
            })
          }}
        />
      ) : null}
      {!isLoading && (!feature || !permissionsQuery.data) ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {getApiErrorMessage(featureQuery.error ?? permissionsQuery.error)}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
