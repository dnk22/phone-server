import { Badge } from '@/components/ui/badge'

export function MenuStatusBadges({
  active,
  visible,
}: {
  active: boolean
  visible: boolean
}) {
  return (
    <div className='flex flex-wrap gap-1'>
      <Badge variant={active ? 'default' : 'secondary'}>
        {active ? 'Hoạt động' : 'Ngừng'}
      </Badge>
      <Badge variant={visible ? 'outline' : 'secondary'}>
        {visible ? 'Hiển thị' : 'Ẩn'}
      </Badge>
    </div>
  )
}
