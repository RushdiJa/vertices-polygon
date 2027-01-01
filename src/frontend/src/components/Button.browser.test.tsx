import { page, userEvent } from 'vitest/browser';
import { createRoot } from 'react-dom/client';
import { afterEach, expect, test, vi } from 'vitest';
import { Button } from './Button';

const host = document.createElement('div');
document.body.append(host);
const root = createRoot(host);
afterEach(() => {
  root.render(null);
});

test('enabled button handles a real click without submitting its form', async () => {
  const onClick = vi.fn();
  const onSubmit = vi.fn((event: React.SyntheticEvent) => {
    event.preventDefault();
  });
  root.render(
    <form onSubmit={onSubmit}>
      <Button onClick={onClick}>Run</Button>
    </form>,
  );
  await page.getByRole('button', { name: 'Run' }).click();
  expect(onClick).toHaveBeenCalledOnce();
  expect(onSubmit).not.toHaveBeenCalled();
});

test('disabled button ignores a real pointer click', async () => {
  const onClick = vi.fn();
  root.render(
    <Button disabled onClick={onClick}>
      Disabled
    </Button>,
  );
  const button = page.getByRole('button', { name: 'Disabled' });
  await expect.element(button).toBeDisabled();
  const element = document.querySelector('button');
  if (!element) throw new Error('Button missing');
  const rect = element.getBoundingClientRect();
  await userEvent.pointer({
    coords: { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 },
    keys: '[MouseLeft]',
  });
  expect(onClick).not.toHaveBeenCalled();
});
