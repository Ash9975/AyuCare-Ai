import { HTMLAttributes, forwardRef } from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'secondary' | 'outline' | 'vata' | 'pitta' | 'kapha' | 'success' | 'warning' | 'error';
  size?: 'sm' | 'md' | 'lg';
}

export const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  ({ children, variant = 'default', size = 'md', className = '', ...props }, ref) => {
    const variantClasses = {
      default: 'bg-sage-100 text-sage-700 border border-sage-200',
      secondary: 'bg-ayurveda-100 dark:bg-ayurveda-900 text-ayurveda-700 dark:text-ayurveda-300 border border-ayurveda-200 dark:border-ayurveda-900',
      outline: 'bg-transparent text-sage-600 border border-sage-300',
      vata: 'bg-dosha-vata/10 text-dosha-vata border border-dosha-vata/20',
      pitta: 'bg-dosha-pitta/10 text-dosha-pitta border border-dosha-pitta/20',
      kapha: 'bg-dosha-kapha/10 text-dosha-kapha border border-dosha-kapha/20',
      success: 'bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300 border border-green-200 dark:border-green-900',
      warning: 'bg-amber-100 dark:bg-amber-900 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-900',
      error: 'bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-900',
    };

    const sizeClasses = {
      sm: 'px-2 py-0.5 text-xs',
      md: 'px-3 py-1 text-sm',
      lg: 'px-4 py-1.5 text-base',
    };

    return (
      <span
        ref={ref}
        className={clsx(
          'inline-flex items-center gap-1.5 rounded-full font-medium',
          variantClasses[variant],
          sizeClasses[size],
          className
        )}
        {...props}
      >
        {children}
      </span>
    );
  }
);

Badge.displayName = 'Badge';
