exports.handler = async () => {
  // Honest 401 until real session/cookie verification is wired
  return {
    statusCode: 401,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ authenticated: false, status: "pending_backend" })
  };
};
