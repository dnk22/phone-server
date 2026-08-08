import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type MenuGroup } from '../types/menu-group.types'
import { formatMenuGroupDate } from '../utils/menu-group-utils'

export function MenuGroupDetail({ group }: { group: MenuGroup }) {
  const rows = [
    ['Mã nhóm', group.group_code],
    ['Tên nhóm', group.group_name],
    ['Ngày tạo', formatMenuGroupDate(group.created_at)],
    ['Ngày cập nhật', formatMenuGroupDate(group.updated_at)],
  ]
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <CardTitle>Thông tin nhóm menu</CardTitle>
      </CardHeader>
      <CardContent>
        <div className='divide-y border'>
          {rows.map(([label, value]) => (
            <div key={label} className='grid grid-cols-3 gap-4 p-4'>
              <span className='text-sm font-medium'>{label}</span>
              <span className='col-span-2 text-sm text-muted-foreground'>
                {value}
              </span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
