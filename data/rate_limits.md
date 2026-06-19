# API Guidelines: Rate Limits and Exponential Backoff

To ensure service reliability, we enforce default rate limits across all API gateways.

## Standard Rate Limits
*   **Sandbox / Trial Accounts**: 60 requests per minute (RPM).
*   **Production Accounts**: 1000 requests per minute (RPM).
*   **Enterprise Tier**: Custom limits based on service agreement agreements.

## HTTP 429 Too Many Requests

If your system exceeds the rate limits, the API gateway will respond with an `HTTP 429 Too Many Requests` status code.

### Headers Returned:
*   `X-RateLimit-Limit`: The maximum number of requests allowed per minute.
*   `X-RateLimit-Remaining`: The remaining number of requests allowed for the current window.
*   `Retry-After`: The number of seconds you must wait before submitting another request.

### Implementing Exponential Backoff

To recover gracefully from an HTTP 429 rate limit block:
1.  **Stop sending requests** immediately when a 429 status is received.
2.  **Wait** for the duration specified in the `Retry-After` header.
3.  If no `Retry-After` header is present, use a random delay with exponential backoff:
    $$\text{Wait Time} = 2^{\text{attempt}} + \text{jitter}$$
    where $\text{jitter}$ is a small random value (e.g., between 0 and 1 seconds) to prevent synchronized retry requests.
