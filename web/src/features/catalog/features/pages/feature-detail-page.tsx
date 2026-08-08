import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft, Pencil } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { FeatureDetail } from '../components/feature-detail'
import { FeatureDetailSkeleton } from '../components/feature-detail-skeleton'
import { FeaturePageHeader } from '../components/feature-page-header'
import { useFeature } from '../hooks/use-feature'
import { useFeaturePermissions } from '../hooks/use-feature-permissions'

const route = getRouteApi('/_authenticated/cms/_system/features/$featureCode')

export function FeatureDetailPage() {
  const { featureCode } = route.useParams()
  const navigate = useNavigate()
  const featureQuery = useFeature(featureCode)
  const permissionsQuery = useFeaturePermissions(featureCode)
  const feature = featureQuery.data

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <FeaturePageHeader
        title={feature?.name ?? 'Chi tiết tính năng'}
        description='Xem metadata tính năng và các quyền trực thuộc.'
        actions={
          <div className='flex gap-2'>
            <Button
              variant='outline'
              onClick={() => navigate({ to: '/cms/features', search: {} })}
            >
              <ArrowLeft size={18} />
              Quay lại
            </Button>
            <Button
              disabled={!feature}
              onClick={() =>
                navigate({
                  to: '/cms/features/$featureCode/edit',
                  params: { featureCode },
                })
              }
            >
              <Pencil size={18} />
              Sửa
            </Button>
          </div>
        }
      />
      {featureQuery.isLoading ? <FeatureDetailSkeleton /> : null}
      {!featureQuery.isLoading && feature ? (
        <FeatureDetail
          feature={feature}
          permissions={permissionsQuery.data?.items ?? []}
          isPermissionsLoading={permissionsQuery.isLoading}
        />
      ) : null}
      {!featureQuery.isLoading && !feature ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {featureQuery.error
              ? getApiErrorMessage(featureQuery.error)
              : 'Không tìm thấy tính năng.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
