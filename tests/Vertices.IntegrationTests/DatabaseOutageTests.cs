using System.Diagnostics;
using System.Net;
using System.Text.Json;
using Vertices.IntegrationTests.Infrastructure;
using Xunit;

namespace Vertices.IntegrationTests;

public sealed class DatabaseOutageTests : IAsyncLifetime
{
    private PostgresTestDatabase _database = null!;
    private VerticesApiFactory _factory = null!;

    public async Task InitializeAsync()
    {
        _database = await PostgresTestDatabase.StartAsync();
        _factory = new VerticesApiFactory("IntegrationTest", _database.ConnectionString);
    }

    public async Task DisposeAsync()
    {
        await _factory.DisposeAsync();
        await _database.DisposeAsync();
    }

    [Fact]
    public async Task GetHealth_WhenPostgresIsStopped_Returns503DegradedPayloadMatchingOpenApi()
    {
        using var client = _factory.CreateClient();

        using var healthyResponse = await client.GetAsync(OpenApiHealthContract.HealthPath);
        Assert.Equal(HttpStatusCode.OK, healthyResponse.StatusCode);

        await _database.StopAsync();

        var stopwatch = Stopwatch.StartNew();
        using var degradedResponse = await client.GetAsync(OpenApiHealthContract.HealthPath);
        stopwatch.Stop();

        Assert.Equal(HttpStatusCode.ServiceUnavailable, degradedResponse.StatusCode);
        Assert.Equal("application/json", degradedResponse.Content.Headers.ContentType?.MediaType);
        Assert.True(degradedResponse.Headers.CacheControl?.NoStore);

        var body = await degradedResponse.Content.ReadAsStringAsync();
        Assert.Equal(HealthContractTests.DegradedBody, body);
        HealthContractTests.AssertNoSensitiveDetails(body, _database.ConnectionString);
        Assert.True(
            stopwatch.Elapsed < TimeSpan.FromSeconds(10),
            $"Degraded health probe took {stopwatch.Elapsed}; it must stay bounded by the 3s probe deadline.");

        using var openApiResponse = await client.GetAsync(OpenApiHealthContract.DocumentPath);
        Assert.Equal(HttpStatusCode.OK, openApiResponse.StatusCode);
        using var openApiDocument = JsonDocument.Parse(await openApiResponse.Content.ReadAsStringAsync());

        OpenApiHealthContract.AssertDocumentsHealthContract(openApiDocument.RootElement);
        OpenApiHealthContract.AssertLiveResponseMatchesSchema(body, openApiDocument.RootElement, "unhealthy");
    }
}
