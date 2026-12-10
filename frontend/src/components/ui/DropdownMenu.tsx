'use client';

import { forwardRef, ReactNode, useState, useRef, useEffect, cloneElement, ReactElement, createContext, useContext } from 'react';
import { clsx } from 'clsx';

interface DropdownContextValue {
  open: boolean;
  setOpen: (open: boolean) => void;
  /** Wraps both the click-catcher and the menu panel so outside-click detection sees panel clicks too. */
  contentRef: React.RefObject<HTMLDivElement | null>;
  triggerRef: React.RefObject<HTMLButtonElement | null>;
}

const DropdownContext = createContext<DropdownContextValue | null>(null);

function useDropdown(): DropdownContextValue {
  const ctx = useContext(DropdownContext);
  if (!ctx) throw new Error('Dropdown components must be used within <DropdownMenu>');
  return ctx;
}

interface DropdownMenuProps {
  children: ReactNode;
}

export const DropdownMenu = ({ children }: DropdownMenuProps) => {
  const [open, setOpen] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  // Close when clicking anywhere outside the menu panel and the trigger.
  // (Clicks inside the panel are handled by the panel itself.)
  useEffect(() => {
    if (!open) return;
    const handleMouseDown = (event: MouseEvent) => {
      const target = event.target as Node;
      if (contentRef.current?.contains(target)) return;
      if (triggerRef.current?.contains(target)) return;
      setOpen(false);
    };
    document.addEventListener('mousedown', handleMouseDown);
    return () => document.removeEventListener('mousedown', handleMouseDown);
  }, [open]);

  // Escape closes the menu and returns focus to its trigger, matching how the
  // trigger's Enter/Space opens it. Without this a keyboard user who opens the
  // menu is stranded inside it.
  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open]);

  return (
    <DropdownContext.Provider value={{ open, setOpen, contentRef, triggerRef }}>
      {children}
    </DropdownContext.Provider>
  );
};

interface DropdownMenuTriggerProps {
  children: ReactNode;
  asChild?: boolean;
}

interface TriggerChildProps {
  ref?: (el: HTMLButtonElement | null) => void;
  [key: string]: unknown;
}

export const DropdownMenuTrigger = forwardRef<HTMLButtonElement, DropdownMenuTriggerProps>(
  ({ children, asChild = false, ...props }, ref) => {
    const { open, setOpen, triggerRef } = useDropdown();

    const triggerProps = {
      onClick: () => setOpen(!open),
      'aria-expanded': open,
      'aria-haspopup': 'menu' as const,
      type: 'button' as const,
      ...props,
    };

    const setRefs = (el: HTMLButtonElement | null) => {
      triggerRef.current = el;
      if (typeof ref === 'function') ref(el);
      else if (ref) (ref as React.MutableRefObject<HTMLButtonElement | null>).current = el;
    };

    if (asChild) {
      const child = children as ReactElement<TriggerChildProps>;
      const childRef = child.props.ref;
      return cloneElement(child, {
        ...triggerProps,
        ref: (el: HTMLButtonElement | null) => {
          setRefs(el);
          if (typeof childRef === 'function') childRef(el);
        },
      });
    }

    return (
      <button ref={setRefs} {...triggerProps}>
        {children}
      </button>
    );
  }
);

DropdownMenuTrigger.displayName = 'DropdownMenuTrigger';

interface DropdownMenuContentProps {
  children?: ReactNode;
  align?: 'start' | 'end' | 'center';
  sideOffset?: number;
  className?: string;
}

export const DropdownMenuContent = forwardRef<HTMLDivElement, DropdownMenuContentProps>(
  ({ children, align = 'end', sideOffset = 4, className = '', ...props }, ref) => {
    const { open, setOpen, contentRef } = useDropdown();

    // The menu panel only exists while open — previously it was always rendered,
    // which left the avatar menu permanently visible on every page.
    if (!open) return null;

    return (
      <div ref={contentRef} className="contents">
        {/* Full-screen click-catcher: clicking anywhere else closes the menu. */}
        <div className="fixed inset-0 z-40" aria-hidden="true" onClick={() => setOpen(false)} />
        {/* Menu panel — above the catcher so item clicks reach the items. */}
        <div
          ref={ref}
          onClick={() => setOpen(false)}
          style={{ marginTop: sideOffset }}
          className={clsx(
            'absolute right-0 top-full mt-1 w-48 origin-top-right rounded-xl bg-card border border-sage-200 shadow-lg z-50',
            align === 'center' && 'left-1/2 -translate-x-1/2',
            align === 'start' && 'left-0 right-auto',
            'animate-in fade-in-0 zoom-in-95 duration-200',
            className
          )}
          {...props}
          role="menu"
        >
          {children}
        </div>
      </div>
    );
  }
);

DropdownMenuContent.displayName = 'DropdownMenuContent';

interface DropdownMenuItemProps {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  className?: string;
  inset?: boolean;
  asChild?: boolean;
}

export const DropdownMenuItem = forwardRef<HTMLButtonElement, DropdownMenuItemProps>(
  ({ children, onClick, disabled = false, className = '', inset = false }, ref) => {
    return (
      <button
        ref={ref}
        role="menuitem"
        onClick={onClick}
        disabled={disabled}
        className={clsx(
          'flex w-full items-center gap-2 px-3 py-2 text-sm text-sage-700',
          'hover:bg-sage-50 focus:bg-sage-50 focus:outline-none',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          inset && 'pl-8',
          className
        )}
      >
        {children}
      </button>
    );
  }
);

DropdownMenuItem.displayName = 'DropdownMenuItem';

interface DropdownMenuSeparatorProps {
  className?: string;
}

export const DropdownMenuSeparator = forwardRef<HTMLDivElement, DropdownMenuSeparatorProps>(
  ({ className = '', ...props }, ref) => (
    <div
      ref={ref}
      className={clsx('h-px bg-sage-200 my-1', className)}
      {...props}
    />
  )
);

DropdownMenuSeparator.displayName = 'DropdownMenuSeparator';
