from pathlib import Path
import shutil

root = Path(__file__).resolve().parent.parent
public = root / "public"

if public.exists():
    shutil.rmtree(public)
public.mkdir()

shutil.copytree(root / "frontend", public / "frontend")
shutil.copytree(root / "admin-dashboard", public / "admin-dashboard")
shutil.copytree(root / "public-assets", public / "public-assets", ignore=shutil.ignore_patterns("shop.mp4", "20261104_204339.mp4", "*.py"))
shutil.copytree(root / "product-images", public / "product-images")
shutil.copy(public / "frontend" / "index.html", public / "index.html")
(public / "admin").mkdir()
shutil.copy(public / "admin-dashboard" / "index.html", public / "admin" / "index.html")

print("Cloudflare Pages output created in public/")
