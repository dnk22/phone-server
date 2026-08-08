import { Badge } from '@/components/ui/badge'

export function FeatureStatusBadge({ active }: { active: boolean }) {
  return (
    <Badge variant={active ? 'default' : 'secondary'}>
      {active ? 'Hoạt động' : 'Ngừng'}
    </Badge>
  )
}
