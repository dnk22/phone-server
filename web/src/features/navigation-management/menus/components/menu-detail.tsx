import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type MenuDetail as MenuDetailType } from '../types/menu.types'
import { formatMenuDate } from '../utils/menu-utils'
import { MenuStatusBadges } from './menu-status-badges'

export function MenuDetail({ menu }: { menu: MenuDetailType }) {
  const rows: Array<[string, React.ReactNode]> = [
    ['Code', menu.code],
    ['Tên menu', menu.name],
    [
      'Nhóm',
      menu.group_name
        ? `${menu.group_name} (${menu.group_code})`
        : 'Không thuộc nhóm',
    ],
    ['Menu cha', menu.parent_id ?? 'Menu cấp cao nhất'],
    [
      'Sản phẩm',
      menu.product_name ? `${menu.product_name} (${menu.product_code})` : '—',
    ],
    [
      'Tính năng',
      menu.feature_name ? `${menu.feature_name} (${menu.feature_code})` : '—',
    ],
    ['Path', menu.path ?? '—'],
    ['Icon', menu.icon ?? '—'],
    ['Thứ tự', menu.sort_order],
    ['Số menu con', menu.child_count],
    [
      'Trạng thái',
      <MenuStatusBadges active={menu.is_active} visible={menu.is_visible} />,
    ],
    ['Ngày tạo', formatMenuDate(menu.created_at)],
    ['Ngày cập nhật', formatMenuDate(menu.updated_at)],
  ]
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <CardTitle>Thông tin menu</CardTitle>
      </CardHeader>
      <CardContent>
        <div className='divide-y border'>
          {rows.map(([label, value]) => (
            <div key={label} className='grid grid-cols-3 gap-4 p-4'>
              <span className='text-sm font-medium'>{label}</span>
              <div className='col-span-2 text-sm break-words text-muted-foreground'>
                {value}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
