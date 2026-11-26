CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  price REAL NOT NULL DEFAULT 0,
  category TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  availability TEXT NOT NULL DEFAULT 'Available',
  latest INTEGER NOT NULL DEFAULT 0,
  createdAt TEXT NOT NULL,
  images TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS uploaded_images (
  id TEXT PRIMARY KEY,
  contentType TEXT NOT NULL,
  dataUrl TEXT NOT NULL
);

INSERT OR IGNORE INTO settings (key, value) VALUES
  ('businessName', 'Saukhilal Paan Bhandar'),
  ('phone', '91774592404'),
  ('address', 'Your Local Market, Your City'),
  ('hours', 'Open daily, 9:00 AM - 9:00 PM'),
  ('tagline', 'Fragrance, flavour & tradition - together');
