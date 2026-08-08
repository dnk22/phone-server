import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { getApiErrorMessage } from '@/services/api/api-error'
import { Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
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
  menuGroupFormSchema,
  type MenuGroupFormValues,
} from '../schemas/menu-group-form-schema'

export function MenuGroupForm({
  mode,
  initialValues,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  mode: 'create' | 'edit'
  initialValues: MenuGroupFormValues
  isSubmitting?: boolean
  onCancel: () => void
  onSubmit: (values: MenuGroupFormValues) => Promise<void>
}) {
  const form = useForm<MenuGroupFormValues>({
    resolver: zodResolver(menuGroupFormSchema),
    defaultValues: initialValues,
  })
  useEffect(() => form.reset(initialValues), [form, initialValues])
  const submit = async (values: MenuGroupFormValues) => {
    form.clearErrors()
    try {
      await onSubmit(values)
    } catch (error) {
      form.setError('root', { message: getApiErrorMessage(error) })
    }
  }
  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(submit)} className='space-y-4'>
        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Thông tin nhóm menu</CardTitle>
          </CardHeader>
          <CardContent className='grid gap-4 sm:grid-cols-2'>
            <FormField
              control={form.control}
              name='group_code'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Mã nhóm</FormLabel>
                  <FormControl>
                    <Input readOnly={mode === 'edit'} {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='group_name'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Tên nhóm</FormLabel>
                  <FormControl>
                    <Input {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>
        {form.formState.errors.root?.message ? (
          <p className='text-sm font-medium text-destructive'>
            {form.formState.errors.root.message}
          </p>
        ) : null}
        <div className='flex flex-col-reverse gap-2 sm:flex-row sm:justify-end'>
          <Button type='button' variant='outline' onClick={onCancel}>
            Hủy
          </Button>
          <Button type='submit' disabled={isSubmitting}>
            {isSubmitting ? <Loader2 className='animate-spin' /> : null}Lưu
          </Button>
        </div>
      </form>
    </Form>
  )
}
