using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;
using Testcontainers.PostgreSql;
using Vertices.Infrastructure.Persistence;
using Xunit;

namespace Vertices.IntegrationTests;

public sealed class MigrationTests
{
    [Fact]
    public async Task Fresh_database_applies_all_migrations_and_rerun_is_idempotent()
    {
        await using var container = new PostgreSqlBuilder("postgres:17.12")
            .WithDatabase("migration_test").WithUsername("test").WithPassword("test_password").Build();
        await container.StartAsync();
        var options = new DbContextOptionsBuilder<VerticesDbContext>().UseNpgsql(container.GetConnectionString()).Options;
        await using var db = new VerticesDbContext(options);
        var migrations = db.Database.GetMigrations().ToArray();
        Assert.NotEmpty(migrations);
        Assert.Empty(await db.Database.GetAppliedMigrationsAsync());
        await db.Database.MigrateAsync();
        Assert.Equal(migrations, await db.Database.GetAppliedMigrationsAsync());
        Assert.Empty(await db.Database.GetPendingMigrationsAsync());
        await db.Database.MigrateAsync();
        Assert.Equal(migrations, await db.Database.GetAppliedMigrationsAsync());
        Assert.True(await db.Database.CanConnectAsync());
    }

    [Fact]
    public async Task Database_at_previous_migration_upgrades_to_latest()
    {
        await using var container = new PostgreSqlBuilder("postgres:17.12")
            .WithDatabase("upgrade_test").WithUsername("test").WithPassword("test_password").Build();
        await container.StartAsync();
        var options = new DbContextOptionsBuilder<VerticesDbContext>().UseNpgsql(container.GetConnectionString()).Options;
        await using var db = new VerticesDbContext(options);
        var migrations = db.Database.GetMigrations().ToArray();
        Assert.NotEmpty(migrations);
        // With one migration the previous version is the empty baseline.
        var previous = migrations.Length > 1 ? migrations[^2] : Migration.InitialDatabase;
        await db.GetService<IMigrator>().MigrateAsync(previous);
        Assert.Equal(migrations.Take(migrations.Length - 1), await db.Database.GetAppliedMigrationsAsync());
        await db.Database.MigrateAsync();
        Assert.Equal(migrations, await db.Database.GetAppliedMigrationsAsync());
        Assert.Empty(await db.Database.GetPendingMigrationsAsync());
    }
}
