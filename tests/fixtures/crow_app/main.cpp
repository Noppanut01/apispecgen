#include "crow_all.h"

int main() {
    crow::SimpleApp app;

    // List all users
    CROW_ROUTE(app, "/api/users").methods("GET"_method)
    ([]{
        return crow::response(200);
    });

    // Create a new user
    CROW_ROUTE(app, "/api/users").methods("POST"_method)
    ([](const crow::request& req){
        return crow::response(201);
    });

    // Get user by ID
    CROW_ROUTE(app, "/api/users/<int>").methods("GET"_method)
    ([](int id){
        return crow::response(200);
    });

    // Update user by ID
    CROW_ROUTE(app, "/api/users/<int>").methods("PUT"_method)
    ([](const crow::request& req, int id){
        return crow::response(200);
    });

    // Delete user by ID
    CROW_ROUTE(app, "/api/users/<int>").methods("DELETE"_method)
    ([](int id){
        return crow::response(204);
    });

    // Search users by name
    CROW_ROUTE(app, "/api/users/search/<string>").methods("GET"_method)
    ([](const std::string& name){
        return crow::response(200);
    });

    // Health check
    CROW_ROUTE(app, "/health").methods("GET"_method)
    ([]{
        return crow::response(200, "OK");
    });

    // Get item with double price param
    CROW_ROUTE(app, "/api/items/<int>/price/<double>").methods("GET"_method)
    ([](int id, double price){
        return crow::response(200);
    });

    app.port(8080).multithreaded().run();
}
