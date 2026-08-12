import { Headphones, Video } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  type FormatDownloadStateMap,
  type VideoInspectResponse,
} from '../types/video-download.types'
import { AudioFormatList } from './audio-format-list'
import { VideoFormatList } from './video-format-list'

type FormatPanelProps = {
  result: VideoInspectResponse
  states: FormatDownloadStateMap
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function FormatPanel({
  result,
  states,
  onDownload,
  onCancel,
}: FormatPanelProps) {
  return (
    <div className='space-y-5'>
      <Card className='gap-0 py-0'>
        <CardHeader className='border-b py-5'>
          <CardTitle className='flex items-center gap-2 text-base'>
            <Video className='size-4 text-emerald-600' />
            Video
          </CardTitle>
        </CardHeader>
        <CardContent>
          <VideoFormatList
            formats={result.videos}
            states={states}
            onDownload={onDownload}
            onCancel={onCancel}
          />
        </CardContent>
      </Card>

      <Card className='gap-0 py-0'>
        <CardHeader className='border-b py-5'>
          <CardTitle className='flex items-center gap-2 text-base'>
            <Headphones className='size-4 text-emerald-600' />
            Audio
          </CardTitle>
        </CardHeader>
        <CardContent>
          <AudioFormatList
            formats={result.audios}
            states={states}
            onDownload={onDownload}
            onCancel={onCancel}
          />
        </CardContent>
      </Card>
    </div>
  )
}
