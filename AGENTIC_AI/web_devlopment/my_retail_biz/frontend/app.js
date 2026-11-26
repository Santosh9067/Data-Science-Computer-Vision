let products = [];
let settings = {};

const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

async function loadData() {
  try {
    const [productResponse, settingsResponse] = await Promise.all([fetch("/api/products"), fetch("/api/settings")]);
    products = await productResponse.json();
    settings = await settingsResponse.json();
  } catch (error) {
    console.error(error);
  }
  applySettings();
  renderProducts("All");
  renderArrivals();
}

function whatsappUrl(message) {
  const phone = settings.phone || "919876543210";
  return `https://wa.me/${phone}?text=${encodeURIComponent(message)}`;
}

function applySettings() {
  const message = `Hello ${settings.businessName || "Saukhilal Paan Bhandar"}, I would like to know more about your products.`;
  ["header-whatsapp", "hero-whatsapp", "story-whatsapp", "cta-whatsapp", "floating-whatsapp"].forEach(id => {
    const element = document.getElementById(id);
    if (element) element.href = whatsappUrl(message);
  });
  if (settings.address) document.getElementById("footer-address").textContent = settings.address;
  if (settings.hours) document.getElementById("footer-hours").textContent = settings.hours;
  document.getElementById("local-schema").textContent = JSON.stringify({
    "@context": "https://schema.org", "@type": "Store",
    name: settings.businessName || "Saukhilal Paan Bhandar",
    description: settings.tagline || "Paan, incense and fragrance store",
    address: settings.address || "Your Local Market, Your City",
    openingHours: "Mo-Su 09:00-21:00"
  });
}

function cardTemplate(product, featured = false) {
  const outOfStock = product.availability === "Out of stock";
  const image = product.images?.[0] || "/product-images/perfume.svg";
  return `<article class="product-card reveal" data-product-id="${product.id}">
    <div class="product-image" role="button" tabindex="0" aria-label="View ${product.name}">
      ${product.latest ? '<span class="badge">NEW</span>' : ""}
      ${featured ? "" : `<span class="stock-badge ${outOfStock ? "out" : ""}">${outOfStock ? "OUT OF STOCK" : "IN STOCK"}</span>`}
      <img src="${image}" alt="${product.name}" loading="lazy">
    </div>
    <div class="product-body">
      <div class="product-meta"><span>${product.category}</span></div>
      <h3 class="product-name">${product.name}</h3>
      <p class="product-description">${product.description}</p>
      <p class="product-price">${currency.format(product.price)}</p>
    </div>
  </article>`;
}

function renderProducts(category) {
  const grid = document.getElementById("product-grid");
  const visible = products.filter(product => product.availability !== "Out of stock" && (category === "All" || product.category === category));
  grid.innerHTML = visible.length ? visible.map(product => cardTemplate(product)).join("") : '<p>No available products in this category.</p>';
  bindCardEvents(grid);
}

function renderArrivals() {
  const grid = document.getElementById("arrival-grid");
  const arrivals = products.filter(product => product.latest && product.availability !== "Out of stock").slice(0, 4);
  grid.innerHTML = arrivals.length ? arrivals.map(product => cardTemplate(product, true)).join("") : '<p>New arrivals will appear here soon.</p>';
  bindCardEvents(grid);
}

function bindCardEvents(container) {
  container.querySelectorAll(".product-card").forEach(card => {
    const open = () => openModal(products.find(product => product.id === card.dataset.productId));
    card.querySelector(".product-image").addEventListener("click", open);
    card.querySelector(".product-image").addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") open();
    });
  });
}

function openModal(product) {
  if (!product) return;
  document.getElementById("modal-image").src = product.images?.[0] || "/product-images/perfume.svg";
  document.getElementById("modal-image").alt = product.name;
  document.getElementById("modal-category").textContent = product.category;
  document.getElementById("modal-name").textContent = product.name;
  document.getElementById("modal-price").textContent = currency.format(product.price);
  document.getElementById("modal-description").textContent = product.description;
  const availability = document.getElementById("modal-availability");
  availability.textContent = product.availability;
  availability.className = `availability ${product.availability === "Out of stock" ? "out" : ""}`;
  document.getElementById("modal-whatsapp").href = whatsappUrl(`Hello, I am interested in ${product.name} (${currency.format(product.price)}). Is it available?`);
  const modal = document.getElementById("product-modal");
  modal.classList.add("open");
  modal.setAttribute("aria-hidden", "false");
  document.body.style.overflow = "hidden";
}

function closeModal() {
  const modal = document.getElementById("product-modal");
  modal.classList.remove("open");
  modal.setAttribute("aria-hidden", "true");
  document.body.style.overflow = "";
}

function setupEvents() {
  document.querySelectorAll(".category-tabs button").forEach(button => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".category-tabs button").forEach(item => item.classList.remove("active"));
      button.classList.add("active");
      renderProducts(button.dataset.category);
    });
  });
  const menuButton = document.querySelector(".menu-button");
  const mobileNav = document.querySelector(".mobile-nav");
  menuButton.addEventListener("click", () => {
    const open = mobileNav.classList.toggle("open");
    menuButton.setAttribute("aria-expanded", String(open));
  });
  mobileNav.querySelectorAll("a").forEach(link => link.addEventListener("click", () => {
    mobileNav.classList.remove("open");
    menuButton.setAttribute("aria-expanded", "false");
  }));
  document.querySelector(".modal-close").addEventListener("click", closeModal);
  document.querySelector(".modal-backdrop").addEventListener("click", closeModal);
  document.addEventListener("keydown", event => { if (event.key === "Escape") closeModal(); });
}

setupEvents();
loadData();
