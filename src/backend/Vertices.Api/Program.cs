using Vertices.Api.Health;
using Vertices.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

var openApiEnabled = builder.Environment.IsDevelopment()
    || builder.Environment.IsEnvironment("IntegrationTest");

builder.Services.AddVerticesInfrastructure(builder.Configuration);
if (openApiEnabled)
{
    builder.Services.AddOpenApi();
}

var app = builder.Build();

app.MapVerticesHealth();
if (openApiEnabled)
{
    app.MapOpenApi();
}

app.Run();

public partial class Program;
