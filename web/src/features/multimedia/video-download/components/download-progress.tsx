import { type FormatDownloadState } from '../types/video-download.types'

type DownloadProgressProps = {
  state: FormatDownloadState
}

function formatSpeed(speed: number): string {
  const units = ['B/s', 'KB/s', 'MB/s', 'GB/s']
  let value = speed
  let unit = units[0]
  for (unit of units) {
    if (value < 1024 || unit === units[units.length - 1]) break
    value /= 1024
  }
  return `${value.toFixed(1)} ${unit}`
}

export function DownloadProgress({ state }: DownloadProgressProps) {
  const progress = Math.min(Math.max(state.progress ?? 0, 0), 100)

  return (
    <div className='mt-2 space-y-1.5'>
      <div className='h-1.5 overflow-hidden rounded-full bg-muted'>
        <div
          className='h-full bg-emerald-600 transition-[width] duration-300'
          style={{ width: `${progress}%` }}
        />
      </div>
      <div className='flex flex-wrap justify-between gap-2 text-xs text-muted-foreground'>
        <span>{progress.toFixed(1)}%</span>
        <span>
          {state.speed ? formatSpeed(state.speed) : null}
          {state.speed && state.eta !== null && state.eta !== undefined
            ? ' · '
            : null}
          {state.eta !== null && state.eta !== undefined
            ? `Còn ${state.eta}s`
            : null}
        </span>
      </div>
    </div>
  )
}
