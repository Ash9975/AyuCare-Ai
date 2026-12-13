'use client';

import { motion } from 'framer-motion';
import { X } from 'lucide-react';
import { ReactNode, useEffect, useId, useRef } from 'react';

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  children: ReactNode;
  title?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full';
  /** Optional description rendered under the title and wired to aria-describedby. */
  description?: string;
  /** Element to focus when the dialog opens (defaults to the dialog itself). */
  initialFocusRef?: React.RefObject<HTMLElement | null>;
}

const sizeClasses = {
  sm: 'max-w-md',
  md: 'max-w-lg',
  lg: 'max-w-2xl',
  xl: 'max-w-4xl',
  full: 'max-w-full',
};

export function Modal({ isOpen, onClose, children, title, size = 'md', description, initialFocusRef }: ModalProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const descId = useId();
  const restoreFocusRef = useRef<HTMLElement | null>(null);

  // Escape closes, focus is moved into the dialog on open and returned to the
  // trigger on close, and the page behind cannot scroll. Without these the
  // dialog is mouse-only: a keyboard user could open it but never leave.
  useEffect(() => {
    if (!isOpen) return;

    restoreFocusRef.current = document.activeElement as HTMLElement | null;

    const focusTimer = window.setTimeout(() => {
      const target = initialFocusRef?.current ?? dialogRef.current;
      target?.focus();
    }, 0);

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.stopPropagation();
        onClose();
      }
    };

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    document.addEventListener('keydown', onKeyDown);

    return () => {
      window.clearTimeout(focusTimer);
      document.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = previousOverflow;
      restoreFocusRef.current?.focus?.();
    };
  }, [isOpen, onClose, initialFocusRef]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="absolute inset-0 bg-black/50"
        onClick={onClose}
        aria-hidden="true"
      />
      <motion.div
        ref={dialogRef}
        tabIndex={-1}
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        // MUST be positioned: the backdrop above is `absolute`, and a
        // positioned sibling always paints over a static one (framer-motion
        // resets transform to `none` after the entrance animation, so the
        // panel cannot rely on a transform for stacking either). Without this
        // the backdrop sits on top of the dialog and every click inside it
        // hits the backdrop's onClose instead of the button.
        className={`relative z-10 bg-card rounded-2xl shadow-xl w-full ${sizeClasses[size]} p-6 outline-none`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? titleId : undefined}
        aria-describedby={description ? descId : undefined}
      >
        {title && (
          <div className="flex items-start justify-between mb-4 gap-4">
            <div>
              <h2 id={titleId} className="text-xl font-semibold text-sage-900">
                {title}
              </h2>
              {description && (
                <p id={descId} className="mt-1.5 text-sm text-sage-600">
                  {description}
                </p>
              )}
            </div>
            <button
              type="button"
              onClick={onClose}
              className="p-2 -m-1 text-sage-400 hover:text-sage-600 rounded-lg hover:bg-sage-100 transition-colors"
              aria-label="Close dialog"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        )}
        <div>{children}</div>
      </motion.div>
    </div>
  );
}
