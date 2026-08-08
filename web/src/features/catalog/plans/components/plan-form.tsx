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
import { SelectDropdown } from '@/components/select-dropdown'
import { type ProductListItem } from '@/features/catalog/products/types/product.types'
import { useProductPermissions } from '../hooks/use-product-permissions'
import {
  planFormSchema,
  type PlanFormValues,
} from '../schemas/plan-form-schema'
import { PlanPermissionSelector } from './plan-permission-selector'

type Props = {
  mode: 'create' | 'edit'
  initialValues: PlanFormValues
  products: ProductListItem[]
  isProductsLoading?: boolean
  isProductsError?: boolean
  isSubmitting?: boolean
  onCancel: () => void
  onSubmit: (values: PlanFormValues) => Promise<void>
}

const durationOptions = [
  { value: 'none', label: 'Không giới hạn' },
  { value: 'day', label: 'Ngày' },
  { value: 'week', label: 'Tuần' },
  { value: 'month', label: 'Tháng' },
  { value: 'year', label: 'Năm' },
]

export function PlanForm({
  mode,
  initialValues,
  products,
  isProductsLoading,
  isProductsError,
  isSubmitting,
  onCancel,
  onSubmit,
}: Props) {
  const form = useForm<PlanFormValues>({
    resolver: zodResolver(planFormSchema),
    defaultValues: initialValues,
  })
  const productCode = useWatch({ control: form.control, name: 'product_code' })
  const permissionCodes = useWatch({
    control: form.control,
    name: 'permission_codes',
  })
  const permissionsQuery = useProductPermissions(productCode)
  const productOptions = products.map((product) => ({
    value: product.code,
    label: `${product.name} (${product.code})`,
  }))

  useEffect(() => {
    form.reset(initialValues)
  }, [form, initialValues])

  async function submit(values: PlanFormValues) {
    form.clearErrors()
    try {
      await onSubmit(values)
    } catch (error) {
      form.setError('root', { message: getApiErrorMessage(error) })
    }
  }

  const numberField = (
    field: {
      value: number | null
      onChange: (value: number | null) => void
      onBlur: () => void
      name: string
      ref: React.Ref<HTMLInputElement>
    },
    nullable = false
  ) => (
    <Input
      type='number'
      min={nullable ? 1 : 0}
      value={field.value ?? ''}
      onBlur={field.onBlur}
      name={field.name}
      ref={field.ref}
      onChange={(event) =>
        field.onChange(
          event.currentTarget.value === '' && nullable
            ? null
            : event.currentTarget.valueAsNumber
        )
      }
    />
  )

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(submit)} className='space-y-4'>
        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Thông tin gói</CardTitle>
          </CardHeader>
          <CardContent className='space-y-4'>
            <FormField
              control={form.control}
              name='product_code'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Sản phẩm
                  </FormLabel>
                  <SelectDropdown
                    defaultValue={field.value}
                    onValueChange={(value) => {
                      field.onChange(value)
                      form.setValue('permission_codes', [], {
                        shouldDirty: true,
                      })
                    }}
                    items={productOptions}
                    isPending={isProductsLoading}
                    isControlled
                    disabled={mode === 'edit' || isProductsError}
                    placeholder='Chọn sản phẩm'
                    className='col-span-4 w-full'
                  />
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='code'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>Code</FormLabel>
                  <FormControl>
                    <Input
                      className='col-span-4'
                      readOnly={mode === 'edit'}
                      {...field}
                    />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='name'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>Tên gói</FormLabel>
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
            <CardTitle>Cấu hình gói</CardTitle>
          </CardHeader>
          <CardContent className='space-y-4'>
            <FormField
              control={form.control}
              name='is_default'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Gói mặc định
                  </FormLabel>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='is_paid'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Có trả phí không?
                  </FormLabel>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='duration_value'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Thời hạn
                  </FormLabel>
                  <FormControl>
                    <div className='col-span-4'>{numberField(field, true)}</div>
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='duration_unit'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>
                    Đơn vị thời hạn
                  </FormLabel>
                  <SelectDropdown
                    defaultValue={field.value ?? undefined}
                    onValueChange={(value) =>
                      field.onChange(value === 'none' ? null : value)
                    }
                    items={durationOptions}
                    isControlled
                    placeholder='Chọn đơn vị'
                    className='col-span-4 w-full'
                  />
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='price_amount'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>Giá</FormLabel>
                  <FormControl>
                    <div className='col-span-4'>{numberField(field)}</div>
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='currency'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>Tiền tệ</FormLabel>
                  <FormControl>
                    <Input
                      className='col-span-4 uppercase'
                      maxLength={3}
                      {...field}
                    />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='sort_order'
              render={({ field }) => (
                <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                  <FormLabel className='col-span-2 text-end'>Thứ tự</FormLabel>
                  <FormControl>
                    <div className='col-span-4'>{numberField(field)}</div>
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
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
                    />
                  </FormControl>
                  <FormMessage className='col-span-4 col-start-3' />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Quyền của gói</CardTitle>
          </CardHeader>
          <CardContent>
            <PlanPermissionSelector
              permissions={permissionsQuery.data?.items ?? []}
              selectedCodes={permissionCodes}
              isLoading={permissionsQuery.isLoading}
              onChange={(codes) =>
                form.setValue('permission_codes', codes, { shouldDirty: true })
              }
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
            disabled={
              isSubmitting ||
              isProductsLoading ||
              isProductsError ||
              permissionsQuery.isLoading
            }
          >
            {isSubmitting ? <Loader2 className='animate-spin' /> : null}Lưu
          </Button>
        </div>
      </form>
    </Form>
  )
}
