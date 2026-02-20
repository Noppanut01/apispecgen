from flask import Flask, Blueprint

app = Flask(__name__)
api = Blueprint("api", __name__, url_prefix="/api")


@app.route("/")
def index():
    """Home page"""
    return "Hello"


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.route("/users/<int:user_id>", methods=["GET", "DELETE"])
def get_user(user_id):
    """Get or delete a user by ID"""
    pass


@app.post("/users")
def create_user():
    """Create a new user"""
    pass


@api.get("/items/<int:item_id>")
def get_item(item_id):
    """Get item by ID"""
    pass
