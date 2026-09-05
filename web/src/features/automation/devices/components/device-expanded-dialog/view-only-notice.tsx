import { ShieldCheck } from 'lucide-react'
import { type ViewOnlyNoticeProps } from '../../types/device-component.types'

export function ViewOnlyNotice({ visible }: ViewOnlyNoticeProps) {
  return visible ? (
    <div className='m-3 mb-0 flex shrink-0 items-center gap-2 border px-3 py-2 text-xs text-muted-foreground'>
      <ShieldCheck className='size-4 shrink-0' />
      View-only access. Device controls are disabled.
    </div>
  ) : null
}
