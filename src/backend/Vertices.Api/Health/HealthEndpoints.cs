using Microsoft.Extensions.Diagnostics.HealthChecks;
using Vertices.Infrastructure.Health;

namespace Vertices.Api.Health;

public static class HealthEndpoints
{
    public const string BackendHealthy = "healthy";
    public const string DatabaseHealthy = "healthy";
    public const string DatabaseUnhealthy = "unhealthy";

    public static IEndpointRouteBuilder MapVerticesHealth(this IEndpointRouteBuilder endpoints)
    {
        endpoints
            .MapGet("/api/health", GetHealthAsync)
            .AllowAnonymous()
            .WithName("GetHealth")
            .WithSummary("Reports API and PostgreSQL readiness.")
            .Produces<HealthResponse>(StatusCodes.Status200OK, "application/json")
            .Produces<HealthResponse>(StatusCodes.Status503ServiceUnavailable, "application/json");

        return endpoints;
    }

    private static async Task<IResult> GetHealthAsync(
        HttpContext context,
        HealthCheckService healthChecks,
        CancellationToken cancellationToken)
    {
        var report = await healthChecks.CheckHealthAsync(
            registration => registration.Name == DatabaseHealthCheck.Name,
            cancellationToken);

        var databaseHealthy = report.Status == HealthStatus.Healthy;
        var response = new HealthResponse
        {
            Backend = BackendHealthy,
            Database = databaseHealthy ? DatabaseHealthy : DatabaseUnhealthy,
        };

        context.Response.Headers.CacheControl = "no-store";

        return Results.Json(
            response,
            statusCode: databaseHealthy ? StatusCodes.Status200OK : StatusCodes.Status503ServiceUnavailable,
            contentType: "application/json");
    }
}
