import { Download, Loader2, RotateCcw, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { type FormatDownloadState } from '../types/video-download.types'
import { DownloadProgress } from './download-progress'

const ACTIVE_STATUSES = new Set([
  'requesting',
  'queued',
  'running',
  'post_processing',
])

const STATUS_LABELS: Record<string, string> = {
  requesting: 'Đang chuẩn bị',
  queued: 'Đang chuẩn bị',
  running: 'Đang tải',
  post_processing: 'Đang xử lý',
  completed: 'Sẵn sàng',
  failed: 'Thất bại',
  cancelled: 'Đã hủy',
}

type FormatDownloadActionProps = {
  formatId: string
  state?: FormatDownloadState
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function FormatDownloadAction({
  formatId,
  state,
  onDownload,
  onCancel,
}: FormatDownloadActionProps) {
  const status = state?.status ?? 'idle'
  const active = ACTIVE_STATUSES.has(status)
  const processing = ['queued', 'running', 'post_processing'].includes(status)
  const retry = status === 'failed' || status === 'cancelled'

  return (
    <div className='min-w-28 sm:min-w-36'>
      <div className='flex items-center justify-end gap-2'>
        {status !== 'idle' ? (
          <span
            className={
              status === 'failed'
                ? 'text-xs font-medium text-destructive'
                : 'text-xs font-medium text-muted-foreground'
            }
          >
            {STATUS_LABELS[status]}
          </span>
        ) : null}
        {active ? (
          <Button
            type='button'
            size='icon'
            variant='outline'
            className='rounded-full'
            disabled={status === 'requesting' || state?.isCancelling}
            onClick={() => void onCancel(formatId)}
            aria-label='Hủy tải xuống'
            title='Hủy tải xuống'
          >
            {status === 'requesting' || state?.isCancelling ? (
              <Loader2 className='animate-spin' />
            ) : (
              <X />
            )}
          </Button>
        ) : (
          <Button
            type='button'
            size='icon'
            className='rounded-full bg-emerald-600 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500'
            onClick={() => void onDownload(formatId)}
            aria-label={retry ? 'Thử tải lại' : 'Tải định dạng này'}
            title={retry ? 'Thử tải lại' : 'Tải định dạng này'}
          >
            {retry ? <RotateCcw /> : <Download />}
          </Button>
        )}
      </div>
      {processing && state ? <DownloadProgress state={state} /> : null}
      {state?.errorMessage ? (
        <p className='mt-1 max-w-56 text-end text-xs break-words text-destructive'>
          {state.errorMessage}
        </p>
      ) : null}
    </div>
  )
}
