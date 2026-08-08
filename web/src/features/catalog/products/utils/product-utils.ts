import { type ProductFilters } from '../schemas/product-filters-schema'
import { type ProductFormValues } from '../schemas/product-form-schema'
import {
  type ListProductsParams,
  type Product,
  type ProductUpdateRequest,
} from '../types/product.types'

export function toListProductsParams(
  search: ProductFilters
): ListProductsParams {
  return {
    page: search.page,
    page_size: search.page_size,
    search: search.search?.trim() || undefined,
    is_active: search.is_active,
    is_registration_enabled: search.is_registration_enabled,
    sort_by: search.sort_by,
    sort_order: search.sort_order,
  }
}

export function productToFormValues(product: Product): ProductFormValues {
  return {
    name: product.name,
    description: product.description ?? '',
    is_active: product.is_active,
    is_registration_enabled: product.is_registration_enabled,
    sort_order: product.sort_order,
  }
}

export function formValuesToUpdateRequest(
  values: ProductFormValues
): ProductUpdateRequest {
  return {
    name: values.name.trim(),
    description: values.description.trim() || null,
    is_active: values.is_active,
    is_registration_enabled: values.is_registration_enabled,
    sort_order: values.sort_order,
  }
}

export function formatProductDate(value: string | null | undefined) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function formatProductValue(value: string | null | undefined) {
  return value?.trim() || '—'
}
