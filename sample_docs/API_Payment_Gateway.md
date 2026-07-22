# Enterprise Payment Gateway Integration API Guide (v2.10)

This API enables e-commerce clients to initialize, authorize, and settle credit card transactions using secure tokenization.

## Endpoint Base URLs
- **Sandbox Testing:** `https://api-sandbox.enterprise-payment.com/v2`
- **Production Server:** `https://api.enterprise-payment.com/v2`

## Authentication
Every HTTP request must include the following headers for authorization:
- `Authorization: Bearer <API_SECRET_KEY>`
- `Content-Type: application/json`
- `X-Gateway-Signature: <SHA256_HASH_OF_PAYLOAD>`

---

## 1. Create a Payment Intent
Initiate a transaction session.

### HTTP Request
`POST /payment-intents`

### Payload Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `amount` | integer | Yes | Amount in smallest currency unit (e.g., `1000` = $10.00). |
| `currency` | string | Yes | 3-letter ISO code (e.g., `usd`, `eur`). |
| `payment_method` | string | Yes | Payment method identifier (e.g., `pm_12345`). |
| `statement_descriptor` | string | No | Custom text appearing on cardholder statement (max 22 chars). |

### Request Payload Example
```json
{
  "amount": 4999,
  "currency": "usd",
  "payment_method": "pm_card_visa_tok_9988",
  "statement_descriptor": "ENTERPRISE PRO PLAN"
}
```

### Response Payload Example (201 Created)
```json
{
  "id": "pi_9081237",
  "status": "requires_capture",
  "amount": 4999,
  "currency": "usd",
  "created_at": 1782976192,
  "client_secret": "secret_abc123xyz_intent_9081237"
}
```

---

## Error Handling & Response Codes
- `400 Bad Request`: Parameter format invalid or missing.
- `401 Unauthorized`: API secret key invalid or expired.
- `402 Payment Required`: Transaction declined by issuing bank (insufficient funds, expired card).
- `429 Too Many Requests`: Rate limit of 60 requests/minute exceeded.
