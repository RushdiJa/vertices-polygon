using System.Xml.Linq;
using ArchUnitNET.Domain;
using ArchUnitNET.Loader;
using ArchUnitNET.xUnit;
using Vertices.Infrastructure.Persistence;
using Xunit;
using static ArchUnitNET.Fluent.ArchRuleDefinition;

namespace Vertices.ArchitectureTests;

public sealed class LayerTests
{
    [Fact]
    public void Inner_layers_do_not_depend_on_outer_layers()
    {
        var architecture = new ArchLoader().LoadAssemblies(
            typeof(VerticesDbContext).Assembly,
            typeof(Vertices.Api.Health.HealthResponse).Assembly).Build();
        Types().That().ResideInAssembly(typeof(VerticesDbContext).Assembly.FullName!)
            .Should().NotDependOnAny(Types().That().ResideInAssembly(typeof(Vertices.Api.Health.HealthResponse).Assembly.FullName!))
            .Check(architecture);
    }

    [Fact]
    public void Direct_project_references_respect_layer_boundaries()
    {
        var root = new DirectoryInfo(AppContext.BaseDirectory);
        while (root != null && !Directory.Exists(Path.Combine(root.FullName, "src", "backend"))) root = root.Parent;
        Assert.NotNull(root);
        var backend = Path.Combine(root.FullName, "src", "backend");
        var allowed = new Dictionary<string, string[]>
        {
            ["Domain"] = [],
            ["Application"] = ["Domain"],
            ["Infrastructure"] = ["Domain", "Application"],
            ["Api"] = ["Application", "Infrastructure"]
        };
        foreach (var (layer, targets) in allowed)
        {
            var project = XDocument.Load(Path.Combine(backend, $"Vertices.{layer}", $"Vertices.{layer}.csproj"));
            foreach (var reference in project.Descendants("ProjectReference"))
            {
                var path = ((string?)reference.Attribute("Include"))!.Replace('\\', '/');
                var name = Path.GetFileNameWithoutExtension(path).Replace("Vertices.", "");
                Assert.Contains(name, targets);
            }
        }
    }
}
