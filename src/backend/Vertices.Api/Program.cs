using Vertices.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddVerticesInfrastructure(builder.Configuration);

var app = builder.Build();

app.Run();

public partial class Program;
