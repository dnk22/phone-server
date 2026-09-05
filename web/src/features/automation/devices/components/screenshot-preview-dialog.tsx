import { Download } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { type ScreenshotPreviewDialogProps } from '../types/device-action.types'

export function ScreenshotPreviewDialog({
  preview,
  onClose,
  onDownload,
}: ScreenshotPreviewDialogProps) {
  return (
    <Dialog open={Boolean(preview)} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className='max-h-[90dvh] gap-0 overflow-hidden p-0 sm:max-w-2xl'>
        <DialogHeader className='border-b px-5 py-4 text-left'>
          <DialogTitle>Screenshot</DialogTitle>
          <DialogDescription className='truncate'>
            {preview?.filename}
          </DialogDescription>
        </DialogHeader>
        <div className='min-h-0 overflow-auto bg-muted/40 p-4'>
          {preview ? (
            <img
              src={preview.url}
              alt='Captured device screen'
              className='mx-auto max-h-[65dvh] max-w-full object-contain'
            />
          ) : null}
        </div>
        <DialogFooter className='border-t px-5 py-4'>
          <Button type='button' variant='outline' onClick={onClose}>
            Close
          </Button>
          <Button type='button' onClick={onDownload}>
            <Download />
            Download
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
