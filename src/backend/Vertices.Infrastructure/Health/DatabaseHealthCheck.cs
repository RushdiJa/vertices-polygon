using System.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.Extensions.Logging;
using Vertices.Infrastructure.Persistence;

namespace Vertices.Infrastructure.Health;

/// <summary>
/// Reports whether the configured PostgreSQL database answers a real <c>SELECT 1</c> probe.
/// </summary>
public sealed class DatabaseHealthCheck(
    VerticesDbContext dbContext,
    ILogger<DatabaseHealthCheck> logger) : IHealthCheck
{
    public const string Name = "database";

    public static readonly TimeSpan ProbeTimeout = TimeSpan.FromSeconds(3);

    public async Task<HealthCheckResult> CheckHealthAsync(
        HealthCheckContext context,
        CancellationToken cancellationToken = default)
    {
        using var timeout = new CancellationTokenSource(ProbeTimeout);
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, timeout.Token);

        try
        {
            var connection = dbContext.Database.GetDbConnection();
            await connection.OpenAsync(linked.Token).ConfigureAwait(false);
            try
            {
                await using var command = connection.CreateCommand();
                command.CommandText = "SELECT 1";
                command.CommandType = CommandType.Text;

                var result = await command.ExecuteScalarAsync(linked.Token).ConfigureAwait(false);
                if (result is int value && value == 1)
                {
                    return HealthCheckResult.Healthy();
                }

                return HealthCheckResult.Unhealthy("Database readiness probe returned an unexpected result.");
            }
            finally
            {
                await connection.CloseAsync().ConfigureAwait(false);
            }
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
        {
            throw;
        }
        catch (Exception exception)
        {
            logger.LogWarning(exception, "Database readiness check failed.");
            return HealthCheckResult.Unhealthy("Database readiness check failed.");
        }
    }
}
