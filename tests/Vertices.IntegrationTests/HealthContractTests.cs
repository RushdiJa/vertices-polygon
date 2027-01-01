using System.Net;
using System.Text.Json;
using Vertices.IntegrationTests.Infrastructure;
using Xunit;

namespace Vertices.IntegrationTests;

[Collection(PostgresCollection.Name)]
public sealed class HealthContractTests(PostgresCollectionFixture postgres)
{
    public const string HealthyBody = "{\"backend\":\"healthy\",\"database\":\"healthy\"}";
    public const string DegradedBody = "{\"backend\":\"healthy\",\"database\":\"unhealthy\"}";

    [Fact]
    public async Task GetHealth_WhenDatabaseReady_Returns200JsonHealthyPayloadWithoutSecrets()
    {
        using var factory = new VerticesApiFactory("IntegrationTest", postgres.Database.ConnectionString);
        using var client = factory.CreateClient();

        using var response = await client.GetAsync(OpenApiHealthContract.HealthPath);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Equal("application/json", response.Content.Headers.ContentType?.MediaType);
        Assert.True(response.Headers.CacheControl?.NoStore);

        var body = await response.Content.ReadAsStringAsync();
        Assert.Equal(HealthyBody, body);
        AssertNoSensitiveDetails(body, postgres.Database.ConnectionString);
    }

    [Fact]
    public async Task OpenApi_DocumentsHealthStatuses_AndLiveHealthyResponseMatchesContract()
    {
        using var factory = new VerticesApiFactory("IntegrationTest", postgres.Database.ConnectionString);
        using var client = factory.CreateClient();

        using var openApiResponse = await client.GetAsync(OpenApiHealthContract.DocumentPath);
        Assert.Equal(HttpStatusCode.OK, openApiResponse.StatusCode);
        Assert.Equal("application/json", openApiResponse.Content.Headers.ContentType?.MediaType);

        using var openApiDocument = JsonDocument.Parse(await openApiResponse.Content.ReadAsStringAsync());
        OpenApiHealthContract.AssertDocumentsHealthContract(openApiDocument.RootElement);

        using var healthResponse = await client.GetAsync(OpenApiHealthContract.HealthPath);
        Assert.Equal(HttpStatusCode.OK, healthResponse.StatusCode);

        var body = await healthResponse.Content.ReadAsStringAsync();
        OpenApiHealthContract.AssertLiveResponseMatchesSchema(body, openApiDocument.RootElement, "healthy");
    }

    internal static void AssertNoSensitiveDetails(string body, string connectionString)
    {
        Assert.DoesNotContain("Host=", body, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("Password", body, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("Username", body, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain(PostgresTestDatabase.Password, body, StringComparison.Ordinal);
        Assert.DoesNotContain(connectionString, body, StringComparison.Ordinal);
        Assert.DoesNotContain("Npgsql", body, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("Exception", body, StringComparison.OrdinalIgnoreCase);
    }
}
