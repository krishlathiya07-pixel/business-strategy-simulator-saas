const ACTION_LABELS: Record<string, string> = {
  increase_marketing: 'Increase Marketing',
  decrease_marketing: 'Decrease Marketing',
  invest_in_rd: 'Invest in R&D',
  expand_market: 'Expand Market',
  hire_employees: 'Hire Employees',
  layoff_employees: 'Layoff Employees',
  launch_product: 'Launch Product',
  cut_costs: 'Cut Costs',
  raise_prices: 'Raise Prices',
  lower_prices: 'Lower Prices',
  raise_price: 'Raise Price',
  cut_price_discount: 'Cut Price / Discount',
  etsy_ads: 'Etsy Ads',
  instagram_content: 'Instagram Content',
  new_design_launch: 'New Design Launch',
  improve_photos_video: 'Improve Photos / Video',
  push_14k: 'Push 14K',
  quality_fix: 'Quality Fix',
  hold: 'Hold',
  init: 'Initial State',
  none: 'No Action',
};

export function formatActionName(action: string): string {
  if (!action) return 'No Action';
  if (ACTION_LABELS[action]) return ACTION_LABELS[action];
  return action
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function formatCurrency(value: unknown, decimals = 2): string {
  const num = Number(value);
  if (!Number.isFinite(num)) return '$0.00';
  const absFormatted = Math.abs(num).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  return num < 0 ? `-$${absFormatted}` : `$${absFormatted}`;
}

export function formatSignedCurrency(value: unknown, decimals = 2): string {
  const num = Number(value);
  if (!Number.isFinite(num)) return '+$0.00';
  const absFormatted = Math.abs(num).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  if (num > 0) return `+$${absFormatted}`;
  if (num < 0) return `-$${absFormatted}`;
  return `$${absFormatted}`;
}

export function formatNumber(value: unknown, digits = 2): string {
  const num = Number(value);
  return Number.isFinite(num) ? num.toFixed(digits) : '0.00';
}
