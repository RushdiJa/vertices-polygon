using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Vertices.Infrastructure.Health;
using Vertices.Infrastructure.Persistence;

namespace Vertices.Infrastructure;

public static class DependencyInjection
{
    public const string ConnectionStringName = "Vertices";

    public static IServiceCollection AddVerticesInfrastructure(
        this IServiceCollection services,
        IConfiguration configuration)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentNullException.ThrowIfNull(configuration);

        var connectionString = configuration.GetConnectionString(ConnectionStringName);
        if (string.IsNullOrWhiteSpace(connectionString))
        {
            throw new InvalidOperationException(
                $"Connection string '{ConnectionStringName}' is not configured. " +
                $"Set ConnectionStrings:{ConnectionStringName} or the ConnectionStrings__{ConnectionStringName} environment variable.");
        }

        services.AddDbContext<VerticesDbContext>(options => options.UseNpgsql(connectionString));

        services.AddHealthChecks()
            .AddCheck<DatabaseHealthCheck>(DatabaseHealthCheck.Name);

        return services;
    }
}
