import { useMemo, useState } from 'react'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { type ResolvedPermission } from '@/features/catalog/permissions/types/permission.types'
import { groupPermissionsByFeature } from '../utils/permission-tree'
import { PlanPermissionGroup } from './plan-permission-group'

type Props = {
  permissions: ResolvedPermission[]
  selectedCodes: string[]
  isLoading?: boolean
  onChange: (codes: string[]) => void
}

export function PlanPermissionSelector({
  permissions,
  selectedCodes,
  isLoading,
  onChange,
}: Props) {
  const [search, setSearch] = useState('')
  const selected = useMemo(() => new Set(selectedCodes), [selectedCodes])
  const groups = useMemo(() => {
    const needle = search.trim().toLowerCase()
    const filtered = needle
      ? permissions.filter((permission) =>
          `${permission.feature_name} ${permission.feature_code} ${permission.name} ${permission.code}`
            .toLowerCase()
            .includes(needle)
        )
      : permissions
    return groupPermissionsByFeature(filtered)
  }, [permissions, search])

  return (
    <div className='space-y-3'>
      <div className='flex flex-wrap items-center justify-between gap-2'>
        <Input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder='Tìm tính năng hoặc quyền...'
          className='max-w-sm'
        />
        <span className='text-sm text-muted-foreground'>
          Đã chọn {selectedCodes.length}
        </span>
      </div>
      <div className='max-h-[32rem] overflow-y-auto border p-3'>
        {isLoading ? (
          <div className='grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4'>
            {Array.from({ length: 6 }).map((_, index) => (
              <Skeleton key={index} className='h-44 rounded-md' />
            ))}
          </div>
        ) : null}
        {!isLoading && groups.length ? (
          <div className='grid grid-cols-1 items-start gap-3 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4'>
            {groups.map((group) => (
              <PlanPermissionGroup
                key={group.featureCode}
                group={group}
                selectedCodes={selected}
                onChange={onChange}
              />
            ))}
          </div>
        ) : null}
        {!isLoading && !groups.length ? (
          <p className='p-6 text-center text-sm text-muted-foreground'>
            Không tìm thấy quyền.
          </p>
        ) : null}
      </div>
    </div>
  )
}
