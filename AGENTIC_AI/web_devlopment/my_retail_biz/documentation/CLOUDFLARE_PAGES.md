# Cloudflare Pages Deployment

## Resources

Create these Cloudflare resources:

- D1 database name: `retail-catalog`
- R2 bucket name: `retail-product-images`

## D1 setup

```powershell
wrangler d1 create retail-catalog
wrangler d1 execute retail-catalog --file=database/schema.sql
wrangler d1 execute retail-catalog --file=database/seed.sql
```

Copy the database ID returned by `d1 create` into `wrangler.toml`.

## R2 setup

```powershell
wrangler r2 bucket create retail-product-images
```

Bind `DB` and `PRODUCT_IMAGES` to the Pages project in Cloudflare Dashboard.

Set this Pages secret:

```powershell
wrangler pages secret put ADMIN_PASSWORD --project-name=saukhilal-paan-bhandar
```

Use a strong unique password. It is required for add, edit, upload and delete operations.

## Deploy

```powershell
npm run build
npx wrangler pages deploy public --project-name=saukhilal-paan-bhandar
```

The first deploy may prompt you to create the Pages project.
