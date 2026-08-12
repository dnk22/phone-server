import {
  type FormatDownloadStateMap,
  type VideoInspectResponse,
} from '../types/video-download.types'
import { FormatPanel } from './format-panel'
import { MediaPreviewCard } from './media-preview-card'

type VideoDownloadResultProps = {
  result: VideoInspectResponse
  states: FormatDownloadStateMap
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function VideoDownloadResult({
  result,
  states,
  onDownload,
  onCancel,
}: VideoDownloadResultProps) {
  return (
    <div className='grid min-w-0 gap-5 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:items-start'>
      <MediaPreviewCard media={result} />
      <FormatPanel
        result={result}
        states={states}
        onDownload={onDownload}
        onCancel={onCancel}
      />
    </div>
  )
}
