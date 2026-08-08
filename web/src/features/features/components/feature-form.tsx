import { useEffect } from 'react'
import { useForm, useWatch } from 'react-hook-form'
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
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import {
  featureFormSchema,
  type FeatureFormValues,
} from '../schemas/feature-form-schema'
import { type Feature } from '../types/feature.types'
import { FeaturePermissionEditor } from './feature-permission-editor'

export function FeatureForm({
  feature,
  initialValues,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  feature: Feature
  initialValues: FeatureFormValues
  isSubmitting?: boolean
  onCancel: () => void
  onSubmit: (values: FeatureFormValues) => Promise<void>
}) {
  const form = useForm<FeatureFormValues>({
    resolver: zodResolver(featureFormSchema),
    defaultValues: initialValues,
  })
  const permissions = useWatch({
    control: form.control,
    name: 'permissions',
  })
  useEffect(() => form.reset(initialValues), [form, initialValues])

  const submit = async (values: FeatureFormValues) => {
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
            <CardTitle>Thông tin tính năng</CardTitle>
          </CardHeader>
          <CardContent className='space-y-4'>
            <div className='grid gap-1 sm:grid-cols-3 sm:items-center'>
              <span className='text-sm font-medium sm:text-end'>Code</span>
              <Input value={feature.code} readOnly className='sm:col-span-2' />
            </div>
            <div className='grid gap-1 sm:grid-cols-3 sm:items-center'>
              <span className='text-sm font-medium sm:text-end'>Sản phẩm</span>
              <Input
                value={`${feature.product_name} (${feature.product_code})`}
                readOnly
                className='sm:col-span-2'
              />
            </div>
            <FormField
              control={form.control}
              name='name'
              render={({ field }) => (
                <FormItem className='grid gap-1 sm:grid-cols-3 sm:items-center'>
                  <FormLabel className='sm:text-end'>Tên tính năng</FormLabel>
                  <FormControl>
                    <Input className='sm:col-span-2' {...field} />
                  </FormControl>
                  <FormMessage className='sm:col-span-2 sm:col-start-2' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='description'
              render={({ field }) => (
                <FormItem className='grid gap-1 sm:grid-cols-3 sm:items-start'>
                  <FormLabel className='pt-2 sm:text-end'>Mô tả</FormLabel>
                  <FormControl>
                    <Textarea className='min-h-24 sm:col-span-2' {...field} />
                  </FormControl>
                  <FormMessage className='sm:col-span-2 sm:col-start-2' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='is_active'
              render={({ field }) => (
                <FormItem className='grid gap-1 sm:grid-cols-3 sm:items-center'>
                  <FormLabel className='sm:text-end'>Hoạt động</FormLabel>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                </FormItem>
              )}
            />
          </CardContent>
        </Card>
        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Quyền thuộc tính năng</CardTitle>
          </CardHeader>
          <CardContent>
            <FeaturePermissionEditor
              control={form.control}
              permissions={permissions}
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
            {isSubmitting ? <Loader2 className='animate-spin' /> : null}
            Lưu
          </Button>
        </div>
      </form>
    </Form>
  )
}
