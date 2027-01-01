using Microsoft.EntityFrameworkCore;

namespace Vertices.Infrastructure.Persistence;

public sealed class VerticesDbContext(DbContextOptions<VerticesDbContext> options) : DbContext(options);
