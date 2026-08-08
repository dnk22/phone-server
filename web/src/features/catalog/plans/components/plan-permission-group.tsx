import { Checkbox } from '@/components/ui/checkbox'
import { type FeaturePermissionGroup } from '../types/plan-permission.types'
import { PlanStatusBadge } from './plan-status-badge'

type Props = {
  group: FeaturePermissionGroup
  selectedCodes: Set<string>
  onChange: (codes: string[]) => void
}

export function PlanPermissionGroup({ group, selectedCodes, onChange }: Props) {
  const activeCodes = group.permissions
    .filter((permission) => permission.is_active)
    .map((permission) => permission.code)
  const selectedActiveCount = activeCodes.filter((code) =>
    selectedCodes.has(code)
  ).length
  const rootChecked =
    selectedActiveCount === 0
      ? false
      : selectedActiveCount === activeCodes.length
        ? true
        : 'indeterminate'

  const toggleGroup = (checked: boolean) => {
    const next = new Set(selectedCodes)
    for (const code of activeCodes) {
      if (checked) next.add(code)
      else next.delete(code)
    }
    onChange([...next])
  }

  return (
    <section className='self-start rounded-md border bg-background'>
      <div className='flex items-start gap-3 border-b p-3'>
        <Checkbox
          className='mt-0.5'
          checked={rootChecked}
          disabled={!activeCodes.length}
          onCheckedChange={(checked) => toggleGroup(checked === true)}
          aria-label={`Chọn quyền của ${group.featureName}`}
        />
        <div className='min-w-0'>
          <p className='text-sm font-semibold break-words'>
            {group.featureName}
          </p>
          <p className='text-xs break-all text-muted-foreground'>
            {group.featureCode}
          </p>
        </div>
      </div>
      <div className='divide-y sm:max-h-64 sm:overflow-y-auto'>
        {group.permissions.map((permission) => {
          const checked = selectedCodes.has(permission.code)
          return (
            <label
              key={permission.code}
              className='grid cursor-pointer grid-cols-[auto_1fr] items-start gap-3 p-3 has-[[disabled]]:cursor-not-allowed'
            >
              <Checkbox
                className='mt-0.5'
                checked={checked}
                disabled={!permission.is_active}
                onCheckedChange={(nextChecked) => {
                  const next = new Set(selectedCodes)
                  if (nextChecked) next.add(permission.code)
                  else next.delete(permission.code)
                  onChange([...next])
                }}
              />
              <span className='min-w-0'>
                <span className='flex flex-wrap items-center gap-2'>
                  <span className='text-sm font-medium break-words'>
                    {permission.name}
                  </span>
                  {!permission.is_active ? (
                    <PlanStatusBadge
                      value={false}
                      trueLabel='Hoạt động'
                      falseLabel='Ngừng'
                    />
                  ) : null}
                </span>
                <span className='block text-xs break-all text-muted-foreground'>
                  {permission.code}
                </span>
                {permission.description ? (
                  <span className='mt-1 block text-xs break-words text-muted-foreground'>
                    {permission.description}
                  </span>
                ) : null}
              </span>
            </label>
          )
        })}
      </div>
    </section>
  )
}
