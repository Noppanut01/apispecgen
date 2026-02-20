using Microsoft.AspNetCore.Builder;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/api/products", () => Results.Ok(new List<object>()));

app.MapPost("/api/products", (object product) => Results.Created("/api/products/1", product));

app.MapGet("/api/products/{id}", (int id) => Results.Ok(new { id }));

app.MapPut("/api/products/{id}", (int id, object product) => Results.Ok(product));

app.MapDelete("/api/products/{id}", (int id) => Results.NoContent());

app.MapGet("/health", () => Results.Ok("Healthy"));

app.Run();
