import { configureStore } from '@reduxjs/toolkit';
import { renderToStaticMarkup } from 'react-dom/server';
import { Provider } from 'react-redux';
import { describe, expect, it } from 'vitest';
import { api } from '../../app/api';
import { HealthCheck } from './HealthCheck';

function renderHealthCheck() {
  const store = configureStore({
    reducer: { [api.reducerPath]: api.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(api.middleware),
  });

  return renderToStaticMarkup(
    <Provider store={store}>
      <HealthCheck />
    </Provider>,
  );
}

describe('HealthCheck', () => {
  it('renders the native action button and an empty live status region initially', () => {
    const html = renderHealthCheck();

    expect(html).toContain('<button type="button">Check System Health</button>');
    expect(html).toContain('<p role="status"></p>');
    expect(html).not.toContain('disabled');
    expect(html).not.toContain('Checking system health');
    expect(html).not.toContain('healthy');
    expect(html).not.toContain('degraded');
  });
});
