# main.py - API + DOCS
from fastapi import FastAPI
from fastapi.responses import JSONResponse, HTMLResponse
import httpx
from bs4 import BeautifulSoup
import re
import os
from typing import Optional

app = FastAPI(title="StreamWave API")

TMDB_API_KEY = "9c514e5ccf41247cdf22b26dd5b33a98"
TARGET_DOMAIN = os.getenv("TARGET_DOMAIN", "api.streamwave.art")

CLIENT = httpx.AsyncClient(timeout=30.0)

# ============================================
# API DOCS PAGE
# ============================================
@app.get("/")
async def docs():
    """API Documentation Page"""
    return HTMLResponse(content="""
<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <title>StreamWave API Docs</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', sans-serif; background: #1a1a2e; color: #fff; padding: 2rem; }
        h1 { color: #00d4ff; margin-bottom: 1rem; }
        h2 { color: #00d4ff; margin: 2rem 0 1rem; }
        .endpoint { background: #16213e; padding: 1rem; margin: 0.5rem 0; border-radius: 8px; }
        .method { color: #00d4ff; font-weight: bold; margin-right: 1rem; }
        .path { color: #fff; }
        .example { color: #888; font-size: 0.9rem; margin-top: 0.5rem; }
        .response { background: #0f0f1a; padding: 1rem; margin: 0.5rem 0; border-radius: 8px; font-size: 0.9rem; }
        code { color: #00d4ff; }
    </style>
</head>
<body>
    <h1>🎬 StreamWave API Documentation</h1>
    <p>API per streaming di Film, Serie TV e Anime</p>
    <p>Base URL: <code>https://api.streamwave.art</code></p>
    
    <h2>📋 Endpoints</h2>
    
    <div class="endpoint">
        <span class="method">GET</span>
        <span class="path">/movie/{tmdbId}?lang=it</span>
        <div class="example">Esempio: <code>/movie/550?lang=it</code></div>
        <div class="response">
            <pre>{
  "success": true,
  "type": "movie",
  "tmdbId": "550",
  "stream_url": "https://cdn.streamwave.art/proxy/hls?d=...",
  "lang": "it"
}</pre>
        </div>
    </div>
    
    <div class="endpoint">
        <span class="method">GET</span>
        <span class="path">/series/{tmdbId}/{season}/{episode}?lang=it</span>
        <div class="example">Esempio: <code>/series/1396/1/1?lang=it</code></div>
        <div class="response">
            <pre>{
  "success": true,
  "type": "series",
  "tmdbId": "1396",
  "season": 1,
  "episode": 1,
  "stream_url": "https://cdn.streamwave.art/proxy/hls?d=...",
  "lang": "it"
}</pre>
        </div>
    </div>
    
    <div class="endpoint">
        <span class="method">GET</span>
        <span class="path">/anime/{tmdbId}</span>
        <div class="example">Esempio: <code>/anime/16498</code></div>
        <div class="response">
            <pre>{
  "success": true,
  "type": "anime",
  "tmdbId": "16498",
  "stream_url": "https://cdn.streamwave.art/proxy/hls?d=...",
  "sources": ["animeunity", "animesaturn"]
}</pre>
        </div>
    </div>
    
    <div class="endpoint">
        <span class="method">GET</span>
        <span class="path">/catalog/animes</span>
        <div class="example">Esempio: <code>/catalog/animes</code></div>
        <div class="response">
            <pre>{
  "success": true,
  "count": 50,
  "data": [
    {
      "tmdbId": 16498,
      "title": "Attack on Titan",
      "poster": "https://image.tmdb.org/t/p/w500/...",
      "year": 2013
    }
  ]
}</pre>
        </div>
    </div>
    
    <div class="endpoint">
        <span class="method">GET</span>
        <span class="path">/catalog/animes/search?q=X</span>
        <div class="example">Esempio: <code>/catalog/animes/search?q=naruto</code></div>
        <div class="response">
            <pre>{
  "success": true,
  "count": 10,
  "data": [
    {
      "tmdbId": 21751,
      "title": "Naruto",
      "poster": "https://image.tmdb.org/t/p/w500/...",
      "year": 2002
    }
  ]
}</pre>
        </div>
    </div>
    
    <h2>🔑 Configurazione</h2>
    <p>TMDB API Key: <code>9c514e5ccf41247cdf22b26dd5b33a98</code></p>
    <p>Base URL TMDB: <code>https://api.tmdb.org/3</code></p>
    
    <h2>📦 Installazione</h2>
    <pre>pip install fastapi uvicorn httpx beautifulsoup4</pre>
    
    <h2>🚀 Run Locale</h2>
    <pre>uvicorn main:app --host 0.0.0.0 --port 8000</pre>
</body>
</html>
""")

# ============================================
# API ENDPOINTS
# ============================================

@app.get("/movie/{tmdbId}")
async def get_movie(tmdbId: str, lang: str = "it"):
    try:
        stream_url = await get_stream_from_vixsrc("movie", tmdbId, lang)
        return JSONResponse({
            "success": True,
            "type": "movie",
            "tmdbId": tmdbId,
            "stream_url": stream_url,
            "lang": lang
        })
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.get("/series/{tmdbId}/{season}/{episode}")
async def get_series(tmdbId: str, season: int, episode: int, lang: str = "it"):
    try:
        stream_url = await get_stream_from_vixsrc("tv", tmdbId, lang, season, episode)
        return JSONResponse({
            "success": True,
            "type": "series",
            "tmdbId": tmdbId,
            "season": season,
            "episode": episode,
            "stream_url": stream_url,
            "lang": lang
        })
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.get("/anime/{tmdbId}")
async def get_anime(tmdbId: str):
    try:
        stream_url = await get_stream_from_animeunity(tmdbId)
        if not stream_url:
            stream_url = await get_stream_from_animesaturn(tmdbId)
        
        if not stream_url:
            return JSONResponse({"success": False, "error": "Anime stream not found"}, status_code=500)
        
        return JSONResponse({
            "success": True,
            "type": "anime",
            "tmdbId": tmdbId,
            "stream_url": stream_url,
            "sources": ["animeunity", "animesaturn"]
        })
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.get("/catalog/animes")
async def get_animes_catalog():
    try:
        animes = await fetch_animes_from_tmdb()
        return JSONResponse({"success": True, "count": len(animes), "data": animes})
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.get("/catalog/animes/search")
async def search_animes(q: str):
    if not q:
        return JSONResponse({"error": "Query required"}, status_code=400)
    
    try:
        response = await CLIENT.get(
            f"https://api.tmdb.org/3/search/tv?api_key={TMDB_API_KEY}&query={q}&include_adult=false&page=1"
        )
        
        results = response.json()["results"]
        animes = [
            {
                "tmdbId": m["id"],
                "title": m["name"],
                "poster": f"https://image.tmdb.org/t/p/w500/{m['poster_path']}",
                "year": m.get("first_air_date_year")
            }
            for m in results
            if 10765 in m.get("genre_ids", [])
        ]
        
        return JSONResponse({"success": True, "count": len(animes), "data": animes})
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

# ============================================
# HELPER FUNCTIONS (same as before)
# ============================================

async def get_stream_from_vixsrc(type: str, tmdbId: str, lang: str = "it", season: Optional[int] = None, episode: Optional[int] = None) -> str:
    if type == "movie":
        embed_url = f"https://vixsrc.to/movie/{tmdbId}?lang={lang}"
    else:
        embed_url = f"https://vixsrc.to/tv/{tmdbId}/{season}/{episode}?lang={lang}"
    
    response = await CLIENT.get(embed_url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")
    
    script_text = ""
    for script in soup.find_all("script"):
        if script.string:
            script_text += script.string
    
    token_match = re.search(r"token':\s*'([a-f0-9]+)'", script_text)
    expires_match = re.search(r"expires':\s*'(\d+)'", script_text)
    
    if not token_match or not expires_match:
        raise Exception("Token not found")
    
    token = token_match.group(1)
    expires = expires_match.group(1)
    playlist_url = f"https://vixsrc.to/playlist/{tmdbId}?ub=1"
    
    return f"https://{TARGET_DOMAIN}/proxy/hls?d={playlist_url}&token={token}&expires={expires}&referer=https://{TARGET_DOMAIN}/"

async def get_stream_from_animeunity(tmdbId: str) -> Optional[str]:
    try:
        search_resp = await CLIENT.get(f"https://api.animeunity.so/search?q={tmdbId}")
        if not search_resp.json().get("results"):
            return None
        
        anime_id = search_resp.json()["results"][0]["id"]
        response = await CLIENT.get(f"https://animeunity.so/video/{anime_id}", headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(response.text, "html.parser")
        
        source_tag = soup.find("video").find("source")
        hls_url = source_tag.get("src")
        
        if not hls_url:
            return None
        
        return f"https://{TARGET_DOMAIN}/proxy/hls?d={hls_url}&referer=https://animeunity.so/"
    except:
        return None

async def get_stream_from_animesaturn(tmdbId: str) -> Optional[str]:
    try:
        response = await CLIENT.get(f"https://animesaturn.tv/anime/{tmdbId}", headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(response.text, "html.parser")
        
        source_tag = soup.find("video").find("source")
        hls_url = source_tag.get("src")
        
        if not hls_url:
            return None
        
        return f"https://{TARGET_DOMAIN}/proxy/hls?d={hls_url}&referer=https://animesaturn.tv/"
    except:
        return None

async def fetch_animes_from_tmdb() -> list:
    response = await CLIENT.get(
        f"https://api.tmdb.org/3/discover/tv?api_key={TMDB_API_KEY}&air_date_year=2024&with_genres=10765&sort_by=popularity.desc"
    )
    
    results = response.json()["results"]
    return [
        {
            "tmdbId": m["id"],
            "title": m["name"],
            "poster": f"https://image.tmdb.org/t/p/w500/{m['poster_path']}",
            "year": m.get("first_air_date_year"),
            "backdrop": f"https://image.tmdb.org/t/p/w500/{m['backdrop_path']}"
        }
        for m in results
    ]

@app.get("/proxy/hls")
async def proxy_hls(d: str, token: str = None, expires: str = None, referer: str = None):
    params = f"d={d}"
    if token: params += f"&token={token}"
    if expires: params += f"&expires={expires}"
    if referer: params += f"&h_referer={referer}"
    
    return JSONResponse({
        "proxy_url": f"https://{TARGET_DOMAIN}/hls/manifest.m3u8?{params}",
        "note": "Usa questo URL nel player video"
    })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))