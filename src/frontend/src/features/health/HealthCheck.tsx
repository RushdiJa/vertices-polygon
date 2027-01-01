import { useLazyGetHealthQuery } from '../../app/api';
import { Button } from '../../components/Button';
import { HEALTH_ERROR, healthCheckView } from './health';

export function HealthCheck() {
  const [trigger, result] = useLazyGetHealthQuery();

  const outcome = result.isFetching ? null : result.isError ? HEALTH_ERROR : (result.data ?? null);
  const view = healthCheckView(result.isFetching, outcome);

  const handleCheck = () => {
    // The lazy trigger forces a fresh request by default (preferCacheValue is
    // false), so every click re-checks the API instead of showing cached data.
    void trigger(undefined);
  };

  return (
    <section aria-labelledby="health-check-heading">
      <h2 id="health-check-heading">System health</h2>
      <Button disabled={view.isChecking} onClick={handleCheck}>
        Check System Health
      </Button>
      <p role="status">{view.message}</p>
    </section>
  );
}
