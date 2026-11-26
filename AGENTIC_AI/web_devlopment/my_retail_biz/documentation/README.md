# Mitti & Marigold Retail Website

A mobile-first retail storefront and no-code product admin dashboard for a local paan, incense, dhoop and fragrance shop.

## Run locally

1. Open a terminal in this project folder.
2. Run:

```powershell
python backend/server.py
```

3. Open <http://localhost:3000>
4. Open <http://localhost:3000/admin>

No package installation or framework setup is required.

## Manage products

Use the admin dashboard to:

- Add a product and upload PNG, JPG or WEBP images
- Enter name, price, category and description
- Mark a product as a latest arrival
- Change availability or hide out-of-stock items
- Edit or delete products

The storefront and admin read the same data from `database/products.json`.

## Before launch

- Replace `database/settings.json` with the real shop name, WhatsApp number and address.
- Replace sample SVG illustrations with photographs in `product-images/`.
- Replace `example.com` in `SEO/sitemap.xml` and `SEO/robots.txt` with the live domain.
- Add the real reviews and verify the shop contact information.

## Project folders

- `frontend/` - storefront files
- `backend/` - Python HTTP server and catalog API
- `admin-dashboard/` - no-code catalog management
- `product-images/` - uploaded and sample product media
- `public-assets/` - reusable public assets
- `documentation/` - setup and operating guides
- `database/` - catalog and shop settings JSON
- `SEO/` - search engine files
- `deployment/` - hosting configuration notes
