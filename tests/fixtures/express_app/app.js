const express = require("express");
const app = express();

app.get("/", (req, res) => {
  res.send("Hello World");
});

app.get("/health", (req, res) => {
  res.json({ status: "ok" });
});

app.get("/users/:userId", (req, res) => {
  res.json({ id: req.params.userId });
});

app.post("/users", (req, res) => {
  res.status(201).json(req.body);
});

app.delete("/users/:userId", (req, res) => {
  res.status(204).send();
});

app.get("/posts/:postId/comments/:commentId", (req, res) => {
  res.json({});
});
