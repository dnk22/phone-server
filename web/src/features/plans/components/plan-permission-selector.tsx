import { useMemo, useState } from 'react'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { type Permission } from '@/features/permissions/types/permission.types'
import { PlanStatusBadge } from './plan-status-badge'

type Props = {
  permissions: Permission[]
  selectedIds: string[]
  isLoading?: boolean
  onChange: (ids: string[]) => void
}

export function PlanPermissionSelector({
  permissions,
  selectedIds,
  isLoading,
  onChange,
}: Props) {
  const [search, setSearch] = useState('')
  const selected = useMemo(() => new Set(selectedIds), [selectedIds])
  const filtered = permissions.filter((permission) =>
    `${permission.name} ${permission.code}`
      .toLowerCase()
      .includes(search.trim().toLowerCase())
  )

  return (
    <div className='space-y-3'>
      <div className='flex flex-wrap items-center justify-between gap-2'>
        <Input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder='Tìm quyền...'
          className='max-w-sm'
        />
        <span className='text-sm text-muted-foreground'>
          Đã chọn {selectedIds.length}
        </span>
      </div>
      <p className='text-sm text-muted-foreground'>
        Chỉ hiển thị các quyền thuộc sản phẩm của gói này.
      </p>
      <div className='divide-y border'>
        {isLoading
          ? Array.from({ length: 4 }).map((_, index) => (
              <Skeleton key={index} className='m-3 h-8' />
            ))
          : null}
        {!isLoading &&
          filtered.map((permission) => {
            const checked = selected.has(permission.id)
            return (
              <label
                key={permission.id}
                className='grid grid-cols-[auto_1fr_auto] items-center gap-3 p-3'
              >
                <Checkbox
                  checked={checked}
                  disabled={!permission.is_active}
                  onCheckedChange={(next) =>
                    onChange(
                      next
                        ? [...selectedIds, permission.id]
                        : selectedIds.filter((id) => id !== permission.id)
                    )
                  }
                />
                <span>
                  <span className='block text-sm font-medium'>
                    {permission.name}
                  </span>
                  <span className='text-xs text-muted-foreground'>
                    {permission.code}
                  </span>
                </span>
                <PlanStatusBadge
                  value={permission.is_active}
                  trueLabel='Hoạt động'
                  falseLabel='Ngừng'
                />
              </label>
            )
          })}
        {!isLoading && !filtered.length ? (
          <p className='p-6 text-center text-sm text-muted-foreground'>
            Không tìm thấy quyền.
          </p>
        ) : null}
      </div>
    </div>
  )
}
