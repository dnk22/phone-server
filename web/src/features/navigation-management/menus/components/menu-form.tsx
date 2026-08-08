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
import { SelectDropdown } from '@/components/select-dropdown'
import { useFeatures } from '@/features/catalog/features/hooks/use-features'
import { type MenuGroupListItem } from '@/features/navigation-management/menu-groups/types/menu-group.types'
import { type ProductListItem } from '@/features/catalog/products/types/product.types'
import {
  menuFormSchema,
  type MenuFormValues,
} from '../schemas/menu-form-schema'
import { type MenuListItem } from '../types/menu.types'

const NONE = '__none__'
const optionalValue = (value: string) => (value === NONE ? '' : value)

export function MenuForm({
  mode,
  menuId,
  disableParent,
  initialValues,
  groups,
  products,
  rootMenus,
  isOptionsLoading,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  mode: 'create' | 'edit'
  menuId?: string
  disableParent?: boolean
  initialValues: MenuFormValues
  groups: MenuGroupListItem[]
  products: ProductListItem[]
  rootMenus: MenuListItem[]
  isOptionsLoading?: boolean
  isSubmitting?: boolean
  onCancel: () => void
  onSubmit: (values: MenuFormValues) => Promise<void>
}) {
  const form = useForm<MenuFormValues>({
    resolver: zodResolver(menuFormSchema),
    defaultValues: initialValues,
  })
  const parentId = useWatch({ control: form.control, name: 'parent_id' })
  const productCode = useWatch({ control: form.control, name: 'product_code' })
  const parent = rootMenus.find((item) => item.id === parentId)
  const featuresQuery = useFeatures(
    {
      page: 1,
      page_size: 100,
      product_code: productCode,
      sort_by: 'name',
      sort_order: 'asc',
    },
    Boolean(productCode)
  )
  useEffect(() => form.reset(initialValues), [form, initialValues])
  const submit = async (values: MenuFormValues) => {
    form.clearErrors()
    try {
      await onSubmit(values)
    } catch (error) {
      form.setError('root', { message: getApiErrorMessage(error) })
    }
  }
  const groupItems = [
    { value: NONE, label: 'Không thuộc nhóm' },
    ...groups.map((group) => ({
      value: group.group_code,
      label: `${group.group_name} (${group.group_code})`,
    })),
  ]
  const parentItems = [
    { value: NONE, label: 'Menu cấp cao nhất' },
    ...rootMenus
      .filter((item) => item.id !== menuId)
      .map((item) => ({
        value: item.id,
        label: `${item.name} (${item.code})`,
      })),
  ]
  const productItems = [
    { value: NONE, label: 'Không gắn sản phẩm' },
    ...products.map((product) => ({
      value: product.code,
      label: `${product.name} (${product.code})`,
    })),
  ]
  const featureItems = [
    { value: NONE, label: 'Không gắn tính năng' },
    ...(featuresQuery.data?.items ?? []).map((feature) => ({
      value: feature.code,
      label: `${feature.name} (${feature.code})`,
    })),
  ]
  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(submit)} className='space-y-4'>
        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Quan hệ menu</CardTitle>
          </CardHeader>
          <CardContent className='grid gap-4 sm:grid-cols-2'>
            <FormField
              control={form.control}
              name='parent_id'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Menu cha</FormLabel>
                  <SelectDropdown
                    defaultValue={field.value || NONE}
                    onValueChange={(value) => {
                      const next = optionalValue(value)
                      field.onChange(next)
                      const selected = rootMenus.find(
                        (item) => item.id === next
                      )
                      if (selected) {
                        form.setValue('group_code', selected.group_code ?? '', {
                          shouldDirty: true,
                        })
                        if (selected.product_code) {
                          form.setValue('product_code', selected.product_code, {
                            shouldDirty: true,
                          })
                          form.setValue('feature_code', '', {
                            shouldDirty: true,
                          })
                        }
                      }
                    }}
                    items={parentItems}
                    isControlled
                    disabled={isOptionsLoading || disableParent}
                    className='w-full'
                  />
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='group_code'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Nhóm menu</FormLabel>
                  <SelectDropdown
                    defaultValue={field.value || NONE}
                    onValueChange={(value) =>
                      field.onChange(optionalValue(value))
                    }
                    items={groupItems}
                    isControlled
                    disabled={Boolean(parentId) || isOptionsLoading}
                    className='w-full'
                  />
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='product_code'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Sản phẩm</FormLabel>
                  <SelectDropdown
                    defaultValue={field.value || NONE}
                    onValueChange={(value) => {
                      field.onChange(optionalValue(value))
                      form.setValue('feature_code', '', { shouldDirty: true })
                    }}
                    items={productItems}
                    isControlled
                    disabled={Boolean(parent?.product_code) || isOptionsLoading}
                    className='w-full'
                  />
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='feature_code'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Tính năng</FormLabel>
                  <SelectDropdown
                    defaultValue={field.value || NONE}
                    onValueChange={(value) =>
                      field.onChange(optionalValue(value))
                    }
                    items={featureItems}
                    isControlled
                    disabled={
                      !productCode ||
                      featuresQuery.isLoading ||
                      featuresQuery.isError
                    }
                    className='w-full'
                  />
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>
        <Card className='border-none shadow-none'>
          <CardHeader>
            <CardTitle>Thông tin menu</CardTitle>
          </CardHeader>
          <CardContent className='grid gap-4 sm:grid-cols-2'>
            <FormField
              control={form.control}
              name='code'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Code</FormLabel>
                  <FormControl>
                    <Input readOnly={mode === 'edit'} {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='name'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Tên menu</FormLabel>
                  <FormControl>
                    <Input {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='path'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Path</FormLabel>
                  <FormControl>
                    <Input
                      placeholder='Có thể để trống cho menu cha'
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='icon'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Icon</FormLabel>
                  <FormControl>
                    <Input {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name='sort_order'
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Thứ tự</FormLabel>
                  <FormControl>
                    <Input
                      type='number'
                      value={field.value}
                      onBlur={field.onBlur}
                      onChange={(event) =>
                        field.onChange(event.currentTarget.valueAsNumber)
                      }
                      name={field.name}
                      ref={field.ref}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <div className='grid grid-cols-2 gap-4'>
              <FormField
                control={form.control}
                name='is_visible'
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Hiển thị</FormLabel>
                    <FormControl>
                      <Switch
                        checked={field.value}
                        onCheckedChange={field.onChange}
                      />
                    </FormControl>
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name='is_active'
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Hoạt động</FormLabel>
                    <FormControl>
                      <Switch
                        checked={field.value}
                        onCheckedChange={field.onChange}
                      />
                    </FormControl>
                  </FormItem>
                )}
              />
            </div>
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
              isSubmitting || isOptionsLoading || featuresQuery.isLoading
            }
          >
            {isSubmitting ? <Loader2 className='animate-spin' /> : null}Lưu
          </Button>
        </div>
      </form>
    </Form>
  )
}
