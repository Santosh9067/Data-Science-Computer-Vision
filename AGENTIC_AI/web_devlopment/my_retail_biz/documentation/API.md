# Catalog API

The API is provided by `backend/server.py`.

- `GET /api/products` - list products sorted by newest first
- `POST /api/products` - add a product
- `PUT /api/products/:id` - update a product
- `DELETE /api/products/:id` - delete a product
- `POST /api/upload` - upload an image as a base64 data URL
- `GET /api/settings` - read shop configuration

Product fields:

```json
{
  "id": "sample-product",
  "name": "Sample Product",
  "price": 120,
  "category": "Agarbatti",
  "description": "Product description",
  "availability": "Available",
  "latest": true,
  "createdAt": "2026-11-24T09:00:00.000Z",
  "images": ["/product-images/sample.jpg"]
}
```
