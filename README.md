# Katona Motors – statikus weboldal

A katonamotors.hu oldal statikus másolata a Webflow-ból kiköltöztetve, Cloudflare Pages-en hostolva.

## Felépítés

| Útvonal | Tartalom |
| --- | --- |
| `public/` | A kiszolgált oldal (ez a Cloudflare Pages kimeneti könyvtára) |
| `public/*.html` | Oldalak: `index`, `rolunk`, `szolgaltatasok`, `kapcsolat`, `404` |
| `public/assets/` | Képek (WebP), CSS, JS, ikonfontok (a Webflow CDN-ről letöltve) |
| `public/assets/fonts/` | Saját hostolású Montserrat és Poppins ([Fontsource](https://fontsource.org), SIL OFL 1.1), a Google Fonts helyett |
| `public/_redirects` | 301-es átirányítások (a Webflow-sablon régi oldalaira) |
| `public/_headers` | Cache- és biztonsági fejlécek |
| `tools/mirror_webflow.py` | Újratölti az oldalakat és a fájlokat a Webflow-ból (amíg a Webflow site él) |
| `tools/convert_webp.py` | A PNG/JPG képeket WebP-re alakítja, és átírja a hivatkozásokat |

A Cloudflare Pages a `/rolunk` címen a `rolunk.html` fájlt szolgálja ki, így az URL-ek ugyanazok maradnak, mint a Webflow-n.
A `data-wf-page` és `data-wf-site` attribútumok, valamint a `webflow.js` szándékosan maradtak benne, mert ezek nélkül nem működnének az animációk és a mobilmenü.

## Cloudflare Pages beállítás

* Framework preset: **None**
* Build command: *(üres)*
* Build output directory: **`public`**
* Production branch: `main`

## Újratöltés a Webflow-ból

```bash
python3 -I tools/mirror_webflow.py
```

```bash
python3 -I tools/convert_webp.py
```

A második parancs kell utána, mert a mirror az eredeti PNG/JPG hivatkozásokat hozza vissza. A konverzióhoz Pillow kell (`pip install pillow`).

Felülírja a `public/*.html` fájlokat és a `public/assets/` alatti fájlokat. A fontokhoz, a `_redirects`, `_headers`, `sitemap.xml` és `robots.txt` fájlokhoz nem nyúl.
