type CanvasTarget = {
  canvas: HTMLCanvasElement
  context: CanvasRenderingContext2D
}

export class StreamCanvasRenderer {
  private readonly targets = new Map<string, CanvasTarget>()
  private backingCanvas: HTMLCanvasElement | null = null
  private backingContext: CanvasRenderingContext2D | null = null

  attach(targetId: string, canvas: HTMLCanvasElement | null) {
    if (!canvas) {
      this.targets.delete(targetId)
      return
    }

    const context = canvas.getContext('2d', { alpha: false })
    if (!context) return

    const target = { canvas, context }
    this.targets.set(targetId, target)
    this.copyLatestFrame(target)
  }

  draw(frame: VideoFrame) {
    try {
      const source = this.ensureBackingCanvas(
        frame.displayWidth,
        frame.displayHeight
      )
      source.context.drawImage(frame, 0, 0)
      for (const target of this.targets.values()) {
        this.copyLatestFrame(target)
      }
    } finally {
      frame.close()
    }
  }

  clearFrame() {
    for (const { canvas, context } of this.targets.values()) {
      context.clearRect(0, 0, canvas.width, canvas.height)
    }
    this.backingCanvas = null
    this.backingContext = null
  }

  private ensureBackingCanvas(width: number, height: number) {
    if (!this.backingCanvas || !this.backingContext) {
      this.backingCanvas = document.createElement('canvas')
      this.backingContext = this.backingCanvas.getContext('2d', {
        alpha: false,
      })
      if (!this.backingContext) {
        throw new Error('Canvas 2D rendering is unavailable')
      }
    }

    if (
      this.backingCanvas.width !== width ||
      this.backingCanvas.height !== height
    ) {
      this.backingCanvas.width = width
      this.backingCanvas.height = height
    }

    return {
      canvas: this.backingCanvas,
      context: this.backingContext,
    }
  }

  private copyLatestFrame(target: CanvasTarget) {
    const source = this.backingCanvas
    if (!source || source.width === 0 || source.height === 0) return

    if (
      target.canvas.width !== source.width ||
      target.canvas.height !== source.height
    ) {
      target.canvas.width = source.width
      target.canvas.height = source.height
    }
    target.context.drawImage(source, 0, 0)
  }
}
