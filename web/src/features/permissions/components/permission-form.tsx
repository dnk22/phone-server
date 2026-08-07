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
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { SelectDropdown } from '@/components/select-dropdown'
import { type ProductListItem } from '@/features/products/types/product.types'
import {
  permissionFormSchema,
  type PermissionFormValues,
} from '../schemas/permission-form-schema'
import { type Permission } from '../types/permission.types'
import { permissionToFormValues } from '../utils/permission-utils'

type PermissionFormProps = {
  permission: Permission
  products: ProductListItem[]
  isProductsLoading?: boolean
  isProductsError?: boolean
  isSubmitting?: boolean
  onCancel: () => void
  onSubmit: (values: PermissionFormValues) => Promise<void>
}

export function PermissionForm({
  permission,
  products,
  isProductsLoading = false,
  isProductsError = false,
  isSubmitting = false,
  onCancel,
  onSubmit,
}: PermissionFormProps) {
  const form = useForm<PermissionFormValues>({
    resolver: zodResolver(permissionFormSchema),
    defaultValues: permissionToFormValues(permission),
  })
  const productOptions = products.map((product) => ({
    value: product.id,
    label: `${product.name} (${product.code})`,
  }))

  useEffect(() => {
    form.reset(permissionToFormValues(permission))
  }, [form, permission])

  async function submit(values: PermissionFormValues) {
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
            <CardTitle>Thông tin quyền</CardTitle>
          </CardHeader>
          <CardContent className='space-y-4'>
            <div className='grid grid-cols-6 items-center gap-x-4 gap-y-1'>
              <span className='col-span-2 text-end text-sm font-medium'>
                Code
              </span>
              <Input
                value={permission.code}
                readOnly
                className='col-span-4'
                aria-label='Code'
              />
            </div>
            <FormField
              control={form.control}
              name='name'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Tên quyền
                  </FormLabel>
                  <FormControl>
                    <Input className='col-span-4' {...field} />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='description'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-start space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 pt-2 text-end'>
                    Mô tả
                  </FormLabel>
                  <FormControl>
                    <Textarea className='col-span-4 min-h-24' {...field} />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Sản phẩm</CardTitle>
          </CardHeader>
          <CardContent>
            <FormField
              control={form.control}
              name='product_id'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Sản phẩm
                  </FormLabel>
                  <SelectDropdown
                    defaultValue={field.value}
                    onValueChange={field.onChange}
                    items={productOptions}
                    isPending={isProductsLoading}
                    isControlled
                    disabled={isProductsError}
                    placeholder='Chọn sản phẩm'
                    className='col-span-4 w-full'
                  />
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Trạng thái</CardTitle>
          </CardHeader>
          <CardContent>
            <FormField
              control={form.control}
              name='is_active'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Hoạt động
                  </FormLabel>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                      className='col-span-4'
                    />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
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
          <Button
            type='submit'
            disabled={isSubmitting || isProductsLoading || isProductsError}
          >
            {isSubmitting ? <Loader2 className='animate-spin' /> : null}
            Lưu thay đổi
          </Button>
        </div>
      </form>
    </Form>
  )
}
