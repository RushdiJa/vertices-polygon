namespace Vertices.Api.Health;

/// <summary>
/// Payload returned by <c>GET /api/health</c>.
/// </summary>
public sealed record HealthResponse
{
    public required string Backend { get; init; }

    public required string Database { get; init; }
}
