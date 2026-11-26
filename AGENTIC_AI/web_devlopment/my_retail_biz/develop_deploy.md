# Develop and Deploy a Retail Website

This guide explains how to build, run, secure, and publish the Saukhilal Paan Bhandar retail website. It is written for learners and includes the complete architectural flow used in this project.

## 1. What This Project Contains

The website has four main parts:

1. **Storefront:** HTML, CSS, and JavaScript in `frontend/`.
2. **Admin dashboard:** Product-management interface in `admin-dashboard/`.
3. **Production API:** Cloudflare Pages Functions in `functions/api/`.
4. **Production database:** Cloudflare D1 in `database/schema.sql` and `database/seed.sql`.

Static assets are stored in:

- `public-assets/` for shared shop graphics.
- `product-images/` for sample product images.

Source folders are converted into the deployable `public/` folder by:

```powershell
python scripts/build_pages.py
```

Do not edit `public/` as the source of truth. Future builds regenerate it.

## 2. Local Development

### Prerequisites

Install:

- Python 3.10 or newer.
- Node.js and npm.
- Git.
- Cloudflare Wrangler.

A project virtual environment can be created with:

```powershell
python -m venv myenv
.\myenv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The first version of this project is also runnable without third-party Python packages:

```powershell
python backend/server.py
```

Open:

- Website: <http://localhost:3000>
- Admin: <http://localhost:3000/admin>

The local Python server uses JSON files. It is intended for development and demonstrations, not for permanent serverless deployment.

## 3. Project Structure

```text
my_retail_biz/
  frontend/                 Storefront pages and scripts
  admin-dashboard/          No-code product management UI
  public-assets/            Shared images and graphics
  product-images/           Sample product images
  functions/api/            Cloudflare Pages Functions
  database/                 D1 schema and seed SQL
  scripts/                  Static build scripts
  backend/                  Local Python server
  public/                   Generated Pages deployment output
  documentation/            Additional project documentation
  wrangler.toml             Cloudflare resource bindings
  develop_deploy.md         This guide
```

## 4. Storefront Architecture

The storefront calls:

- `GET /api/products`
- `GET /api/settings`

The browser code in `frontend/app.js` renders:

- Featured products.
- Latest arrivals.
- Category filters.
- Product detail modal.
- WhatsApp inquiry links.

For a new product category:

1. Add the category in the database/API.
2. Add the filter button in `frontend/index.html`.
3. Confirm the admin category list in `admin-dashboard/index.html`.

## 5. Admin Dashboard Architecture

The admin dashboard can:

- Add products.
- Edit names and prices.
- Change descriptions.
- Upload images.
- Mark latest arrivals.
- Hide out-of-stock items.
- Delete products.

The browser sends an admin password in the `x-admin-password` header. The secret must match a Cloudflare Pages environment secret.

In a new terminal:

```powershell
wrangler pages secret put ADMIN_PASSWORD --project-name=saukhilal-paan-bhandar
```

Enter a strong unique password. Never place the password in source code or commit it to Git.

After opening `/admin`, enter the password in the prompt. It is stored only in browser session storage.

## 6. Cloudflare Pages Deployment

Cloudflare Pages serves the static website and runs Pages Functions.

Install Wrangler:

```powershell
npm install --global wrangler@4.20.5
wrangler login
wrangler --version
```

Build the static output:

```powershell
npm run build
```

Create the Pages project:

```powershell
wrangler pages project create saukhilal-paan-bhandar --production-branch main
```

Deploy:

```powershell
wrangler pages deploy public --project-name=saukhilal-paan-bhandar --branch=main --commit-dirty=true
```

The deployment returns two kinds of addresses:

- Preview address: `https://<deployment-id>.saukhilal-paan-bhandar.pages.dev`
- Production address: `https://saukhilal-paan-bhandar.pages.dev`

The production address stays stable. Preview IDs change after deployments.

## 7. Cloudflare D1 Database

D1 stores products, shop settings, and small uploaded image records.

Create D1:

```powershell
wrangler d1 create retail-catalog
```

Cloudflare returns a database ID. Put it into `wrangler.toml`:

```toml
[[d1_databases]]
binding = "DB"
database_name = "retail-catalog"
database_id = "YOUR_DATABASE_ID"
```

Create tables:

```powershell
$sql = Get-Content -Raw database/schema.sql
wrangler d1 execute retail-catalog --remote --yes --command=$sql
```

Seed sample products:

```powershell
$sql = Get-Content -Raw database/seed.sql
wrangler d1 execute retail-catalog --remote --yes --command=$sql
```

Inspect the catalog:

```powershell
wrangler d1 execute retail-catalog --remote --command="SELECT id,name,price,availability,latest FROM products;"
```

D1 is durable, unlike the local JSON file. Pages Functions read and write it using SQL.

## 8. Product Image Storage

This project has two image paths:

1. **Existing static images** use `/product-images/...` and are built into Pages.
2. **Admin uploads** are stored as small data URLs in the D1 `uploaded_images` table and retrieved through `/api/images/:id`.

This avoids R2 for a small catalog. Limit uploads in the admin/API to PNG, JPG, and WEBP, and keep individual files small.

For large production catalogs or unlimited media growth, enable R2:

```powershell
wrangler r2 bucket create retail-product-images
```

Then bind `PRODUCT_IMAGES` to the Pages project and update the upload Function to save objects in R2.

## 9. Pages API Endpoints

### Public

- `GET /api/products` returns the catalog.
- `GET /api/settings` returns shop settings.
- `GET /api/health` confirms database and upload bindings.
- `GET /api/images/:id` serves uploaded images.

### Protected admin operations

- `POST /api/products` creates a product.
- `PUT /api/products/:id` updates a product.
- `DELETE /api/products/:id` deletes a product.
- `POST /api/upload` uploads a product image.

Admin operations require:

```text
x-admin-password: YOUR_ADMIN_PASSWORD
```

Never expose the password in HTML or JavaScript source. Wrangler Secrets are only the server-side value.

## 10. Bindings in Cloudflare Dashboard

Open:

**Workers & Pages → saukhilal-paan-bhandar → Settings → Bindings**

Verify:

- D1 binding name: `DB`
- Database: `retail-catalog`
- Secret: `ADMIN_PASSWORD`

Redeploy after changing bindings.

## 11. Testing a Deployment

Test health:

```powershell
Invoke-RestMethod https://saukhilal-paan-bhandar.pages.dev/api/health
```

Test catalog:

```powershell
Invoke-RestMethod https://saukhilal-paan-bhandar.pages.dev/api/products
```

Test settings:

```powershell
Invoke-RestMethod https://saukhilal-paan-bhandar.pages.dev/api/settings
```

Open:

- Storefront: `https://saukhilal-paan-bhandar.pages.dev`
- Admin: `https://saukhilal-paan-bhandar.pages.dev/admin`

Test on desktop and mobile. Verify:

- Images fit without clipping.
- Category filters work.
- WhatsApp links open the correct number.
- The admin password works.
- Add, edit, stock, latest-arrival, delete, and image flows work.

## 12. Custom Domain

A custom domain requires a separately purchased domain. It is not provided by Cloudflare Pages or the temporary tunnel alone.

Possible setup:

1. Register `your-domain.com` with a registrar.
2. In Cloudflare Pages, open **Custom domains**.
3. Add the domain and follow Cloudflare DNS instructions.
4. Keep DNS records pointing to Pages.
5. Wait for Cloudflare SSL to activate.

The website can run permanently without a custom domain at the `.pages.dev` address. Do not use Cloudflare nameservers unless you are intentionally moving DNS for the purchased domain to Cloudflare.

## 13. Publishing Updates

Make source changes in:

- `frontend/` for website display.
- `admin-dashboard/` for admin UI.
- `functions/api/` for API behavior.
- `database/` for schema and seed data.
- `public-assets/` for shared images.

Then run:

```powershell
cd C:\Users\Santosh\Downloads\MY_GITHUB_REPO\Data-Science-Computer-Vision\AGENTIC_AI\web_devlopment\my_retail_biz
npm run build
wrangler pages deploy public --project-name=saukhilal-paan-bhandar --branch=main --commit-dirty=true
```

If the site and admin are linked to GitHub, Cloudflare Pages can also deploy automatically on push. Add GitHub integration in the Pages project for that workflow.

## 14. Security Checklist

- Never commit API secrets or passwords.
- Use strong unique passwords.
- Keep `ADMIN_PASSWORD` in Pages Secrets.
- Do not expose private certificates or tunnel credentials.
- Back up D1 regularly.
- Use HTTPS URLs only.
- Limit image file size.
- Add Cloudflare Access protection to `/admin` for stronger public security.
- Replace sample reviews and placeholder contact details before launch.

## 15. Backups

Export D1 regularly:

```powershell
wrangler d1 export retail-catalog --remote --output=retail-catalog-backup.sql
```

Back up source files and uploaded images before major changes. Store database backups outside the public website folder.

## 16. Common Problems

### The deployed API returns no products

Check:

- D1 binding name is `DB`.
- `schema.sql` was executed.
- `seed.sql` was executed.
- The database ID is correct.

### Add/edit/delete says Unauthorized

Check:

- `ADMIN_PASSWORD` is set in Pages Secrets.
- The prompt password exactly matches it.
- Browser session storage is using the current password.

### Image upload fails

Check:

- The file is PNG, JPG, or WEBP.
- It is under the configured size limit.
- The `uploaded_images` table exists.
- The API received `x-admin-password`.

### A change does not appear

- Run `npm run build` again.
- Redeploy Pages.
- Open the production `.pages.dev` URL.
- Clear browser cache or hard refresh.
- Confirm the correct deployment is promoted to production.

### Custom domain does not resolve

- The domain must be purchased and registered first.
- DNS at the registrar must point to the Cloudflare or Pages configuration.
- Wait for DNS propagation.
- Do not confuse a Cloudflare Account zone with a registered domain.

## 17. Permanent URL Options

Choose the stable public address after launch:

- **Free Pages domain:** `https://saukhilal-paan-bhandar.pages.dev`
- **Purchased custom domain:** `https://your-domain.com`
- **Free temporary tunnel:** random hostname while a local computer is running
- **Named tunnel:** stable while a local computer and tunnel remain running

A Cloudflare Pages URL is independent of the local computer. It remains available as long as the Cloudflare Pages deployment and D1 database remain valid.

## 18. Recommended Learning Sequence

A beginner should practice in this order:

1. Run the local Python website.
2. Modify one product in D1 or JSON.
3. Understand API requests in browser developer tools.
4. Add a product from the admin dashboard.
5. Build static Pages output.
6. Deploy Pages.
7. Bind D1.
8. Configure admin secrets.
9. Test all CRUD operations.
10. Add R2 only when large image storage is required.
11. Purchase a custom domain only when a permanent branded URL is needed.

The key learning principle is to keep concerns separate: frontend presentation, API behavior, database data, image storage, DNS, and hosting deployment.
