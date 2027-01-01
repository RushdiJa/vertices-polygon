using System.Net;
using Vertices.IntegrationTests.Infrastructure;
using Xunit;

namespace Vertices.IntegrationTests;

[Collection(PostgresCollection.Name)]
public sealed class OpenApiExposureTests(PostgresCollectionFixture postgres)
{
    [Theory]
    [InlineData("Development")]
    [InlineData("IntegrationTest")]
    public async Task OpenApiDocument_IsExposed_InDevelopmentAndIntegrationTestHosts(string environment)
    {
        using var factory = new VerticesApiFactory(environment, postgres.Database.ConnectionString);
        using var client = factory.CreateClient();

        using var response = await client.GetAsync(OpenApiHealthContract.DocumentPath);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Equal("application/json", response.Content.Headers.ContentType?.MediaType);
    }

    [Fact]
    public async Task ProductionHost_HidesOpenApiDocument_ButServesHealthContract()
    {
        using var factory = new VerticesApiFactory("Production", postgres.Database.ConnectionString);
        using var client = factory.CreateClient();

        using var openApiResponse = await client.GetAsync(OpenApiHealthContract.DocumentPath);
        Assert.Equal(HttpStatusCode.NotFound, openApiResponse.StatusCode);

        using var healthResponse = await client.GetAsync(OpenApiHealthContract.HealthPath);
        Assert.Equal(HttpStatusCode.OK, healthResponse.StatusCode);
        Assert.Equal(HealthContractTests.HealthyBody, await healthResponse.Content.ReadAsStringAsync());
    }
}
