import { type PlanFilters } from '../schemas/plan-filters-schema'
import { type PlanFormValues } from '../schemas/plan-form-schema'
import {
  type CreatePlanRequest,
  type ListPlansParams,
  type PlanDetail,
  type UpdatePlanRequest,
} from '../types/plan.types'

export const emptyPlanFormValues: PlanFormValues = {
  product_code: '',
  code: '',
  name: '',
  description: '',
  is_default: false,
  is_paid: false,
  duration_value: null,
  duration_unit: null,
  price_amount: 0,
  currency: 'VND',
  is_active: true,
  sort_order: 0,
  permission_codes: [],
}

export function planToFormValues(plan: PlanDetail): PlanFormValues {
  return {
    product_code: plan.product_code,
    code: plan.code,
    name: plan.name,
    description: plan.description ?? '',
    is_default: plan.is_default,
    is_paid: plan.is_paid,
    duration_value: plan.duration_value,
    duration_unit: plan.duration_unit,
    price_amount: plan.price_amount,
    currency: plan.currency,
    is_active: plan.is_active,
    sort_order: plan.sort_order,
    permission_codes: plan.permission_codes,
  }
}

function metadata(values: PlanFormValues) {
  return {
    name: values.name.trim(),
    description: values.description.trim() || null,
    is_default: values.is_default,
    is_paid: values.is_paid,
    duration_value: values.duration_value,
    duration_unit: values.duration_unit,
    price_amount: values.price_amount,
    currency: values.currency.trim().toUpperCase(),
    is_active: values.is_active,
    sort_order: values.sort_order,
  }
}

export function formValuesToCreatePlan(
  values: PlanFormValues
): CreatePlanRequest {
  return {
    product_code: values.product_code,
    code: values.code.trim(),
    ...metadata(values),
  }
}

export function getPlanMetadataChanges(
  initial: PlanFormValues,
  current: PlanFormValues
): UpdatePlanRequest {
  const before = metadata(initial)
  const after = metadata(current)
  return Object.fromEntries(
    Object.entries(after).filter(
      ([key, value]) => value !== before[key as keyof typeof before]
    )
  ) as UpdatePlanRequest
}

export function permissionCodesChanged(
  initialCodes: string[],
  currentCodes: string[]
) {
  const normalize = (codes: string[]) => [...new Set(codes)].sort().join(',')
  return normalize(initialCodes) !== normalize(currentCodes)
}

export function toListPlansParams(search: PlanFilters): ListPlansParams {
  return {
    page: search.page,
    page_size: search.page_size,
    search: search.search || undefined,
    product_code: search.product_code,
    is_active: search.is_active,
    is_default: search.is_default,
    is_paid: search.is_paid,
    sort_by: search.sort_by,
    sort_order: search.sort_order,
  }
}

export function formatPlanPrice(amount: number, currency: string) {
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(amount)
}

export function formatPlanDate(value: string) {
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}
