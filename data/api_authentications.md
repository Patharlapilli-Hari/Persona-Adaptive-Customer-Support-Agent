# API Authentication Guide: Bearer Token Authentication

To authenticate your requests to our APIs, you must include a standard Authorization header using the Bearer token scheme.

## Header Configuration Requirements

Every API request to a protected endpoint must include the following HTTP header:

```http
Authorization: Bearer <YOUR_ACCESS_TOKEN>
```

### Parameter Details:
*   **Header Name**: `Authorization` (case-insensitive in HTTP/2, but recommended capitalized for compatibility).
*   **Scheme**: `Bearer` (followed by a single space, then the token value).
*   **Token**: Your base64-encoded JSON Web Token (JWT) or account API token.

### Header Example:
```http
POST /v1/data HTTP/1.1
Host: api.adsparkx.com
Authorization: Bearer sx_live_8f837da28b7a10243e8b
Content-Type: application/json
```

### Error Responses:
*   **401 Unauthorized**: Missing or malformed header, or expired token.
*   **403 Forbidden**: Invalid token permissions or scope.
