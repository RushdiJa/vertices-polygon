import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { Button } from './Button';

describe('Button', () => {
  it('renders one native button with type="button" and its label by default', () => {
    expect(renderToStaticMarkup(<Button>Check System Health</Button>)).toBe(
      '<button type="button">Check System Health</button>',
    );
  });

  it('lets callers opt into another native button type', () => {
    expect(renderToStaticMarkup(<Button type="submit">Save</Button>)).toBe(
      '<button type="submit">Save</button>',
    );
    expect(renderToStaticMarkup(<Button type="reset">Reset</Button>)).toBe(
      '<button type="reset">Reset</button>',
    );
  });

  it('forwards native props such as disabled, name and aria-label', () => {
    const html = renderToStaticMarkup(
      <Button
        aria-label="Check system health"
        className="custom"
        data-testid="health"
        disabled
        name="action"
        title="Runs a health check"
        value="check-health"
      >
        Check System Health
      </Button>,
    );

    expect(html.startsWith('<button ')).toBe(true);
    expect(html.endsWith('>Check System Health</button>')).toBe(true);
    expect(html).toContain('type="button"');
    expect(html).toContain('disabled=""');
    expect(html).toContain('class="custom"');
    expect(html).toContain('name="action"');
    expect(html).toContain('value="check-health"');
    expect(html).toContain('aria-label="Check system health"');
    expect(html).toContain('title="Runs a health check"');
    expect(html).toContain('data-testid="health"');
    expect(html.split('<button').length - 1).toBe(1);
  });

  it('keeps native semantics instead of role or aria-disabled substitutes', () => {
    const html = renderToStaticMarkup(<Button disabled>Check System Health</Button>);

    expect(html).not.toContain('role=');
    expect(html).not.toContain('aria-disabled');
    expect(html).toContain('disabled=""');
  });
});
