import type { ComponentPropsWithoutRef } from 'react';

export type ButtonProps = ComponentPropsWithoutRef<'button'>;

/**
 * Unstyled wrapper around a single native `<button>`.
 *
 * `type` defaults to `"button"` so a button inside a form never submits it by
 * accident; callers opt into `type="submit"` or `type="reset"` explicitly.
 * Styling, labelling, `disabled`, focus and activation stay native.
 */
export function Button({ type = 'button', ...buttonProps }: ButtonProps) {
  return <button type={type} {...buttonProps} />;
}
