use actix_web::{web, App, HttpServer, HttpResponse, get, post, put, delete};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
struct User {
    id: u32,
    name: String,
    email: String,
}

/// List all users
#[get("/api/users")]
async fn get_users() -> HttpResponse {
    HttpResponse::Ok().json(vec![] as Vec<User>)
}

/// Create a new user
#[post("/api/users")]
async fn create_user(body: web::Json<User>) -> HttpResponse {
    HttpResponse::Created().json(body.into_inner())
}

/// Get user by ID
#[get("/api/users/{id}")]
async fn get_user(path: web::Path<u32>) -> HttpResponse {
    HttpResponse::Ok().finish()
}

/// Update user
#[put("/api/users/{id}")]
async fn update_user(path: web::Path<u32>, body: web::Json<User>) -> HttpResponse {
    HttpResponse::Ok().json(body.into_inner())
}

/// Delete user
#[delete("/api/users/{id}")]
async fn delete_user(path: web::Path<u32>) -> HttpResponse {
    HttpResponse::NoContent().finish()
}

/// Health check
#[get("/health")]
async fn health() -> HttpResponse {
    HttpResponse::Ok().body("OK")
}

/// Get user orders
#[get("/api/users/{user_id}/orders/{order_id}")]
async fn get_user_order(path: web::Path<(u32, u32)>) -> HttpResponse {
    HttpResponse::Ok().finish()
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    HttpServer::new(|| {
        App::new()
            .service(get_users)
            .service(create_user)
            .service(get_user)
            .service(update_user)
            .service(delete_user)
            .service(health)
            .service(get_user_order)
    })
    .bind("127.0.0.1:8080")?
    .run()
    .await
}
