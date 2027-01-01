using System.Text.Json;
using Xunit;

namespace Vertices.IntegrationTests.Infrastructure;

/// <summary>
/// Compares live <c>GET /api/health</c> payloads against the generated OpenAPI contract.
/// </summary>
internal static class OpenApiHealthContract
{
    public const string DocumentPath = "/openapi/v1.json";
    public const string HealthPath = "/api/health";

    public static void AssertDocumentsHealthContract(JsonElement document)
    {
        var operation = document
            .GetProperty("paths")
            .GetProperty(HealthPath)
            .GetProperty("get");

        var responses = operation.GetProperty("responses");
        var okSchema = GetResponseSchemaReference(responses, "200");
        var unavailableSchema = GetResponseSchemaReference(responses, "503");

        Assert.Equal(okSchema, unavailableSchema);

        var schemaName = okSchema.Split('/')[^1];
        var schema = document.GetProperty("components").GetProperty("schemas").GetProperty(schemaName);

        Assert.Equal("object", schema.GetProperty("type").GetString());

        var required = schema.GetProperty("required")
            .EnumerateArray()
            .Select(value => value.GetString())
            .OrderBy(name => name)
            .ToArray();
        Assert.Equal(new[] { "backend", "database" }, required);

        var properties = schema.GetProperty("properties");
        Assert.Equal(2, properties.EnumerateObject().Count());
        Assert.Equal("string", properties.GetProperty("backend").GetProperty("type").GetString());
        Assert.Equal("string", properties.GetProperty("database").GetProperty("type").GetString());
    }

    public static void AssertLiveResponseMatchesSchema(
        string body,
        JsonElement openApiDocument,
        string expectedDatabaseStatus)
    {
        var schema = ResolveHealthSchema(openApiDocument);

        using var payload = JsonDocument.Parse(body);
        var root = payload.RootElement;
        Assert.Equal(JsonValueKind.Object, root.ValueKind);

        var schemaProperties = schema.GetProperty("properties").EnumerateObject().ToDictionary(p => p.Name, p => p.Value);
        var payloadProperties = root.EnumerateObject().ToDictionary(p => p.Name, p => p.Value);

        Assert.Equal(schemaProperties.Keys.OrderBy(name => name), payloadProperties.Keys.OrderBy(name => name));

        foreach (var requiredName in schema.GetProperty("required").EnumerateArray().Select(value => value.GetString()!))
        {
            Assert.True(payloadProperties.ContainsKey(requiredName), $"Missing required property '{requiredName}'.");
        }

        foreach (var (name, value) in payloadProperties)
        {
            Assert.Equal("string", schemaProperties[name].GetProperty("type").GetString());
            Assert.Equal(JsonValueKind.String, value.ValueKind);
        }

        Assert.Equal("healthy", root.GetProperty("backend").GetString());
        Assert.Equal(expectedDatabaseStatus, root.GetProperty("database").GetString());
    }

    private static string GetResponseSchemaReference(JsonElement responses, string statusCode)
    {
        var response = responses.GetProperty(statusCode);
        var schema = response.GetProperty("content").GetProperty("application/json").GetProperty("schema");
        var reference = schema.GetProperty("$ref").GetString();

        Assert.False(string.IsNullOrWhiteSpace(reference));
        return reference!;
    }

    private static JsonElement ResolveHealthSchema(JsonElement openApiDocument)
    {
        var operation = openApiDocument
            .GetProperty("paths")
            .GetProperty(HealthPath)
            .GetProperty("get");
        var reference = GetResponseSchemaReference(operation.GetProperty("responses"), "200");
        var schemaName = reference.Split('/')[^1];

        return openApiDocument.GetProperty("components").GetProperty("schemas").GetProperty(schemaName);
    }
}
