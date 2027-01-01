# syntax=docker/dockerfile:1
# Multi-stage image for the Vertices API: build and publish with the pinned .NET SDK,
# bundle the committed EF Core migrations, then run as a non-root user on the ASP.NET runtime.

FROM mcr.microsoft.com/dotnet/sdk:10.0.404 AS build
WORKDIR /src

COPY global.json Directory.Build.props .editorconfig ./
COPY .config/dotnet-tools.json ./.config/
COPY src/backend/Vertices.Api/Vertices.Api.csproj src/backend/Vertices.Api/packages.lock.json ./src/backend/Vertices.Api/
COPY src/backend/Vertices.Application/Vertices.Application.csproj src/backend/Vertices.Application/packages.lock.json ./src/backend/Vertices.Application/
COPY src/backend/Vertices.Domain/Vertices.Domain.csproj src/backend/Vertices.Domain/packages.lock.json ./src/backend/Vertices.Domain/
COPY src/backend/Vertices.Infrastructure/Vertices.Infrastructure.csproj src/backend/Vertices.Infrastructure/packages.lock.json ./src/backend/Vertices.Infrastructure/
RUN dotnet restore src/backend/Vertices.Api/Vertices.Api.csproj --locked-mode

COPY src/backend/Vertices.Api ./src/backend/Vertices.Api
COPY src/backend/Vertices.Application ./src/backend/Vertices.Application
COPY src/backend/Vertices.Domain ./src/backend/Vertices.Domain
COPY src/backend/Vertices.Infrastructure ./src/backend/Vertices.Infrastructure

RUN dotnet publish src/backend/Vertices.Api/Vertices.Api.csproj --configuration Release --no-restore --output /publish

# The placeholder connection string only satisfies the design-time host while the bundle is
# built; the bundle reads ConnectionStrings__Vertices at run time.
RUN dotnet tool restore \
    && ConnectionStrings__Vertices="Host=127.0.0.1;Port=1;Database=vertices_design;Username=design;Password=***" \
       dotnet ef migrations bundle \
         --project src/backend/Vertices.Infrastructure \
         --startup-project src/backend/Vertices.Api \
         --output /publish/efbundle \
         --force

FROM mcr.microsoft.com/dotnet/aspnet:10.0.15 AS runtime
WORKDIR /app
ENV ASPNETCORE_URLS=http://+:8080 \
    ASPNETCORE_ENVIRONMENT=Production
COPY --from=build /publish/ ./
COPY src/backend/Vertices.Api/entrypoint.sh ./entrypoint.sh
RUN chmod 0555 /app/entrypoint.sh /app/efbundle
EXPOSE 8080
USER $APP_UID
ENTRYPOINT ["/app/entrypoint.sh"]
