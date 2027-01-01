using Microsoft.EntityFrameworkCore;
using Testcontainers.PostgreSql;
using Vertices.Infrastructure.Persistence;
using Xunit;

namespace Vertices.IntegrationTests.Infrastructure;

/// <summary>
/// Isolated PostgreSQL 17.12 container pinned to the project image release, with the
/// committed EF migrations applied so readiness probes hit a real migrated database.
/// </summary>
public sealed class PostgresTestDatabase : IAsyncDisposable
{
    public const string Image = "postgres:17.12";
    public const string Password = "vertices_test_password";

    private readonly PostgreSqlContainer _container;
    private bool _stopped;

    private PostgresTestDatabase(PostgreSqlContainer container)
    {
        _container = container;
        ConnectionString = container.GetConnectionString();
    }

    public string ConnectionString { get; }

    public static async Task<PostgresTestDatabase> StartAsync()
    {
        var container = new PostgreSqlBuilder(Image)
            .WithDatabase("vertices")
            .WithUsername("vertices")
            .WithPassword(Password)
            .Build();

        await container.StartAsync();

        var database = new PostgresTestDatabase(container);
        await using var dbContext = CreateDbContext(database.ConnectionString);
        await dbContext.Database.MigrateAsync();

        return database;
    }

    public async Task StopAsync()
    {
        if (_stopped)
        {
            return;
        }

        _stopped = true;
        await _container.StopAsync();
    }

    public async ValueTask DisposeAsync()
    {
        await _container.DisposeAsync();
    }

    private static VerticesDbContext CreateDbContext(string connectionString)
    {
        var options = new DbContextOptionsBuilder<VerticesDbContext>()
            .UseNpgsql(connectionString)
            .Options;

        return new VerticesDbContext(options);
    }
}

[CollectionDefinition(Name)]
public sealed class PostgresCollection : ICollectionFixture<PostgresCollectionFixture>
{
    public const string Name = "postgres";
}

public sealed class PostgresCollectionFixture : IAsyncLifetime
{
    public PostgresTestDatabase Database { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        Database = await PostgresTestDatabase.StartAsync();
    }

    public async Task DisposeAsync()
    {
        await Database.DisposeAsync();
    }
}
