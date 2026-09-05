import { type NormalizedPoint } from '../types/stream-internal.types'
import { type StreamMetadata } from '../types/stream.types'

export function normalizeScreenPoint(
  clientX: number,
  clientY: number,
  bounds: DOMRect,
  metadata: StreamMetadata | null
): NormalizedPoint | null {
  if (!metadata || bounds.width <= 0 || bounds.height <= 0) return null

  const rotated = metadata.rotation === 90 || metadata.rotation === 270
  const sourceWidth = rotated ? metadata.height : metadata.width
  const sourceHeight = rotated ? metadata.width : metadata.height
  const scale = Math.min(
    bounds.width / sourceWidth,
    bounds.height / sourceHeight
  )
  const renderedWidth = sourceWidth * scale
  const renderedHeight = sourceHeight * scale
  const left = bounds.left + (bounds.width - renderedWidth) / 2
  const top = bounds.top + (bounds.height - renderedHeight) / 2
  const displayX = (clientX - left) / renderedWidth
  const displayY = (clientY - top) / renderedHeight
  if (displayX < 0 || displayX > 1 || displayY < 0 || displayY > 1) {
    return null
  }

  switch (metadata.rotation) {
    case 90:
      return { x: displayY, y: 1 - displayX }
    case 180:
      return { x: 1 - displayX, y: 1 - displayY }
    case 270:
      return { x: 1 - displayY, y: displayX }
    default:
      return { x: displayX, y: displayY }
  }
}
