import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Download, Loader2, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import {
  videoDownloadSchema,
  type VideoDownloadFormValues,
} from '../schemas/video-download.schema'

type VideoDownloadFormProps = {
  isInspecting: boolean
  onInspect: (url: string) => Promise<void>
  onReset: () => void
}

export function VideoDownloadForm({
  isInspecting,
  onInspect,
  onReset,
}: VideoDownloadFormProps) {
  const form = useForm<VideoDownloadFormValues>({
    resolver: zodResolver(videoDownloadSchema),
    defaultValues: { url: '' },
  })
  const url = useWatch({ control: form.control, name: 'url' })

  async function submit(values: VideoDownloadFormValues) {
    await onInspect(values.url)
  }

  function clear() {
    form.reset({ url: '' })
    onReset()
  }

  return (
    <Form {...form}>
      <form
        className='mx-auto w-full max-w-4xl'
        onSubmit={form.handleSubmit(submit)}
      >
        <FormField
          control={form.control}
          name='url'
          render={({ field }) => (
            <FormItem>
              <FormLabel className='sr-only'>URL video</FormLabel>
              <div className='flex flex-col gap-3 sm:flex-row'>
                <div className='relative min-w-0 flex-1'>
                  <FormControl>
                    <Input
                      {...field}
                      type='url'
                      inputMode='url'
                      autoComplete='url'
                      placeholder='Dán URL video vào đây...'
                      className='h-12 pe-11 text-base md:text-base'
                      disabled={isInspecting}
                    />
                  </FormControl>
                  {url ? (
                    <Button
                      type='button'
                      variant='ghost'
                      size='icon'
                      className='absolute end-1 top-1/2 size-9 -translate-y-1/2'
                      onClick={clear}
                      disabled={isInspecting}
                      aria-label='Xóa URL'
                      title='Xóa URL'
                    >
                      <X />
                    </Button>
                  ) : null}
                </div>
                <Button
                  type='submit'
                  size='lg'
                  className='h-12 bg-emerald-600 px-6 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500'
                  disabled={isInspecting}
                >
                  {isInspecting ? (
                    <Loader2 className='animate-spin' />
                  ) : (
                    <Download />
                  )}
                  {isInspecting ? 'Đang kiểm tra...' : 'Tải xuống'}
                </Button>
              </div>
              <FormMessage />
            </FormItem>
          )}
        />
      </form>
    </Form>
  )
}
