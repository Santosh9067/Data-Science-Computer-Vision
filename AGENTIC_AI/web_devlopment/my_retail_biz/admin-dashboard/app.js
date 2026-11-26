let products = [];
let imageUrls = [];
let adminPassword = sessionStorage.getItem("retailAdminPassword") || "";

function requestAdminPassword() {
  if (adminPassword) return true;
  adminPassword = prompt("Enter the admin password") || "";
  if (adminPassword) sessionStorage.setItem("retailAdminPassword", adminPassword);
  return Boolean(adminPassword);
}

const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

async function api(url, options = {}) {
  const response = await fetch(url, { ...options, headers: { "Content-Type": "application/json", "x-admin-password": adminPassword, ...(options.headers || {}) } });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong");
  return data;
}

async function loadProducts() {
  products = await api("/api/products");
  updateStats();
  renderProducts();
}

function updateStats() {
  document.getElementById("total-count").textContent = products.length;
  document.getElementById("stock-count").textContent = products.filter(product => product.availability !== "Out of stock").length;
  document.getElementById("latest-count").textContent = products.filter(product => product.latest).length;
}

function renderProducts() {
  const search = document.getElementById("search").value.toLowerCase();
  const category = document.getElementById("filter-category").value;
  const visible = products.filter(product => product.name.toLowerCase().includes(search) && (category === "All categories" || product.category === category));
  document.getElementById("product-list").innerHTML = visible.map(product => {
    const image = product.images?.[0] || "/product-images/perfume.svg";
    return `<div class="table-row" data-id="${product.id}">
      <div class="product-cell"><img src="${image}" alt=""><div><strong>${escapeHtml(product.name)}</strong><small>${product.availability}</small></div></div>
      <span>${product.category}</span><strong>${currency.format(product.price)}</strong>
      <span><span class="status ${product.availability === "Out of stock" ? "out" : ""}">${product.availability}</span>${product.latest ? '<span class="status latest">NEW</span>' : ""}</span>
      <div class="row-actions"><button class="icon-button edit" type="button" title="Edit product" data-action="edit">Edit</button><button class="icon-button delete" type="button" title="Delete product" data-action="delete">Delete</button></div>
    </div>`;
  }).join("") || '<div class="table-row"><span>No products found.</span></div>';

  document.querySelectorAll("[data-action]").forEach(button => button.addEventListener("click", async event => {
    const id = event.target.closest(".table-row").dataset.id;
    if (event.target.dataset.action === "edit") openForm(products.find(product => product.id === id));
    if (event.target.dataset.action === "delete" && confirm("Delete this product? This cannot be undone.")) {
      try { await api(`/api/products/${id}`, { method: "DELETE" }); showToast("Product deleted"); await loadProducts(); }
      catch (error) { showToast(error.message); }
    }
  }));
}

function escapeHtml(value) {
  const element = document.createElement("div");
  element.textContent = value;
  return element.innerHTML;
}

function openForm(product = null) {
  document.getElementById("product-drawer").classList.add("open");
  document.getElementById("product-drawer").setAttribute("aria-hidden", "false");
  document.getElementById("form-title").textContent = product ? "Edit product" : "Add product";
  document.getElementById("form-kicker").textContent = product ? "Update catalog" : "New catalog item";
  document.getElementById("product-id").value = product?.id || "";
  document.getElementById("name").value = product?.name || "";
  document.getElementById("price").value = product?.price ?? "";
  document.getElementById("category").value = product?.category || "Paan Products";
  document.getElementById("description").value = product?.description || "";
  document.getElementById("availability").value = product?.availability || "Available";
  document.getElementById("latest").checked = Boolean(product?.latest);
  imageUrls = product?.images ? [...product.images] : [];
  renderPreview();
}

function closeForm() {
  document.getElementById("product-drawer").classList.remove("open");
  document.getElementById("product-drawer").setAttribute("aria-hidden", "true");
  document.getElementById("product-form").reset();
  imageUrls = [];
  renderPreview();
}

function renderPreview() {
  document.getElementById("image-preview").innerHTML = imageUrls.map(url => `<img src="${url}" alt="Product preview">`).join("");
}

async function uploadImages(files) {
  const remaining = 4 - imageUrls.length;
  for (const file of [...files].slice(0, remaining)) {
    const data = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
    const result = await api("/api/upload", { method: "POST", body: JSON.stringify({ data }) });
    imageUrls.push(result.url);
  }
  renderPreview();
}

async function saveProduct(event) {
  event.preventDefault();
  const id = document.getElementById("product-id").value;
  const payload = {
    name: document.getElementById("name").value,
    price: Number(document.getElementById("price").value),
    category: document.getElementById("category").value,
    description: document.getElementById("description").value,
    availability: document.getElementById("availability").value,
    latest: document.getElementById("latest").checked,
    images: imageUrls
  };
  const saveButton = document.getElementById("save-product");
  saveButton.disabled = true;
  try {
    await api(id ? `/api/products/${id}` : "/api/products", { method: id ? "PUT" : "POST", body: JSON.stringify(payload) });
    showToast(id ? "Product updated" : "Product added");
    closeForm();
    await loadProducts();
  } catch (error) { showToast(error.message); }
  saveButton.disabled = false;
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2800);
}

document.getElementById("add-product").addEventListener("click", () => openForm());
document.querySelector(".close").addEventListener("click", closeForm);
document.getElementById("cancel-form").addEventListener("click", closeForm);
document.querySelector(".drawer-backdrop").addEventListener("click", closeForm);
document.getElementById("product-form").addEventListener("submit", saveProduct);
document.getElementById("image-files").addEventListener("change", event => uploadImages(event.target.files).catch(error => showToast(error.message)));
document.getElementById("search").addEventListener("input", renderProducts);
document.getElementById("filter-category").addEventListener("change", renderProducts);
if (requestAdminPassword()) {
  loadProducts().catch(error => showToast(error.message));
} else {
  showToast("Admin password is required");
}
