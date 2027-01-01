using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;

namespace Vertices.IntegrationTests.Infrastructure;

public sealed class VerticesApiFactory : WebApplicationFactory<Program>
{
    private readonly string _environment;
    private readonly string _connectionString;

    public VerticesApiFactory(string environment, string connectionString)
    {
        _environment = environment;
        _connectionString = connectionString;
    }

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment(_environment);
        builder.UseSetting("ConnectionStrings:Vertices", _connectionString);
        builder.UseSetting("Logging:LogLevel:Default", "Warning");
    }
}
