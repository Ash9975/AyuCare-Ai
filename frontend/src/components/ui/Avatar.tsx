'use client';

import { forwardRef, HTMLAttributes, useState } from 'react';
import { clsx } from 'clsx';

export interface AvatarProps extends HTMLAttributes<HTMLDivElement> {
  src?: string;
  alt?: string;
  fallback?: string;
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl';
  shape?: 'circle' | 'square';
}

const sizeClasses = {
  xs: 'w-6 h-6 text-xs',
  sm: 'w-8 h-8 text-sm',
  md: 'w-10 h-10 text-base',
  lg: 'w-12 h-12 text-lg',
  xl: 'w-16 h-16 text-xl',
};

export const Avatar = forwardRef<HTMLDivElement, AvatarProps>(
  ({ src, alt, fallback, size = 'md', shape = 'circle', className = '', ...props }, ref) => {
    const [imageError, setImageError] = useState(false);

    if (src && !imageError) {
      return (
        <img
          ref={ref as React.Ref<HTMLImageElement>}
          src={src}
          alt={alt || fallback || 'Avatar'}
          className={clsx(
            sizeClasses[size],
            shape === 'circle' ? 'rounded-full' : 'rounded-xl',
            'object-cover',
            className
          )}
          onError={() => setImageError(true)}
          {...props}
        />
      );
    }

    // Fallback avatar
    const bgColors = [
      'bg-ayurveda-100 dark:bg-ayurveda-900 text-ayurveda-700 dark:text-ayurveda-300',
      'bg-dosha-vata/10 text-dosha-vata',
      'bg-dosha-pitta/10 text-dosha-pitta',
      'bg-dosha-kapha/10 text-dosha-kapha',
      'bg-sage-100 text-sage-700',
    ];

    // Use fallback char to determine color
    const charCode = fallback?.charCodeAt(0) || 0;
    const bgColor = bgColors[charCode % bgColors.length];

    return (
      <div
        ref={ref}
        className={clsx(
          sizeClasses[size],
          shape === 'circle' ? 'rounded-full' : 'rounded-xl',
          'flex items-center justify-center font-medium',
          bgColor,
          className
        )}
        {...props}
      >
        {fallback || '?'}
      </div>
    );
  }
);

Avatar.displayName = 'Avatar';
