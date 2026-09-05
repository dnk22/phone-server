import { MonitorOff } from 'lucide-react'

export function StreamUnavailable() {
  return (
    <div className='flex min-h-0 flex-1 flex-col items-center justify-center gap-2 rounded-md border border-white/10 px-4 text-center text-neutral-400'>
      <MonitorOff className='size-6' />
      <span className='text-xs'>Streaming unavailable</span>
    </div>
  )
}
