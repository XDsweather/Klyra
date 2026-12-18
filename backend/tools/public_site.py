"""Explicit file allowlist for the public site. Never mount the dashboard or the repo."""
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "static"
PUBLIC = ROOT / "public"
PACKAGE = "Klyra-Windows.zip"
FILES = {"/": PUBLIC/"index.html", "/pitch/": ROOT/"pitch/index.html",
         "/shop/": PUBLIC/"shop/index.html", "/"+PACKAGE: ROOT.parent/PACKAGE}
for name in ["css/tokens.css", "css/base.css", "css/landing.css", "js/examples.js",
             "vendor/icons.svg", "vendor/fonts/fonts.css"]:
    FILES["/"+name] = STATIC/name
for path in (STATIC/"vendor/fonts").glob("*.woff2"):
    FILES["/vendor/fonts/"+path.name] = path
for name in ["shop.css", "shop.js", "catalog.json"]:
    FILES["/shop/"+name] = PUBLIC/"shop"/name
for name in ["app.js", "style.css", "content.js"]:
    FILES["/pitch/"+name] = ROOT/"pitch"/name

for name, file in list(FILES.items()):
    if name.startswith("/vendor/fonts/"):
        FILES["/pitch"+name] = file

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)

@app.api_route("/{resource:path}", methods=["GET", "HEAD"])
async def serve(resource: str):
    if resource in ("shop", "pitch"):
        return RedirectResponse("/"+resource+"/", status_code=308)
    path = FILES.get("/"+resource)
    if not path or not path.is_file() or path.is_symlink():
        raise HTTPException(404)
    shop = resource.startswith("shop/")
    scripts = " https://telegram.org" if shop else ""
    frames = "https://web.telegram.org https://*.telegram.org" if shop else "'none'"
    headers = {
        "Content-Security-Policy": f"default-src 'self'; script-src 'self'{scripts}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors {frames}; base-uri 'none'; form-action 'none'",
        "X-Content-Type-Options":"nosniff", "Permissions-Policy":"camera=(), microphone=(), geolocation=()",
        "Referrer-Policy":"no-referrer", "Cache-Control":"no-cache, no-transform",
    }
    return FileResponse(path, filename=PACKAGE if resource == PACKAGE else None, headers=headers)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8787, access_log=False, server_header=False)
