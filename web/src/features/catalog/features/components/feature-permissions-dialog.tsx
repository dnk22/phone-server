import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useFeaturePermissions } from '../hooks/use-feature-permissions'
import { type FeatureListItem } from '../types/feature.types'
import { FeaturePermissionTable } from './feature-permission-table'

export function FeaturePermissionsDialog({
  feature,
  onOpenChange,
}: {
  feature: FeatureListItem | null
  onOpenChange: (open: boolean) => void
}) {
  const query = useFeaturePermissions(feature?.code ?? '', Boolean(feature))
  return (
    <Dialog open={Boolean(feature)} onOpenChange={onOpenChange}>
      <DialogContent className='sm:max-w-4xl'>
        <DialogHeader>
          <DialogTitle>Quyền của {feature?.name}</DialogTitle>
          <DialogDescription>{feature?.code}</DialogDescription>
        </DialogHeader>
        <FeaturePermissionTable
          permissions={query.data?.items ?? []}
          isLoading={query.isLoading}
        />
      </DialogContent>
    </Dialog>
  )
}
