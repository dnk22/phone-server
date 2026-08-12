import {
  type AudioFormat,
  type FormatDownloadStateMap,
} from '../types/video-download.types'
import { AudioFormatItem } from './audio-format-item'

type AudioFormatListProps = {
  formats: AudioFormat[]
  states: FormatDownloadStateMap
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function AudioFormatList({
  formats,
  states,
  onDownload,
  onCancel,
}: AudioFormatListProps) {
  if (!formats.length) {
    return (
      <p className='py-5 text-sm text-muted-foreground'>
        Không có định dạng audio khả dụng.
      </p>
    )
  }

  return (
    <div className='divide-y'>
      {formats.map((format) => (
        <AudioFormatItem
          key={format.format_id}
          format={format}
          state={states[format.format_id]}
          onDownload={onDownload}
          onCancel={onCancel}
        />
      ))}
    </div>
  )
}
