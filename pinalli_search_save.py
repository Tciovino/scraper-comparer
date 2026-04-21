from curl_cffi import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import urllib.parse

def analizza_prodotto(session, url):
    try:
        resp_prod = session.get(url, impersonate="chrome120", timeout=15)
        if resp_prod.status_code != 200:
            return None

        soup = BeautifulSoup(resp_prod.text, "lxml")

        product_data = {
            "ID": url.split('-')[-1],
            "Nome": "",
            "Prezzo": "0.00",
            "Immagine": "",
            "URL": url
        }

        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            try:
                data = json.loads(script.string)
                items = data if isinstance(data, list) else data.get("@graph", [data])
                for item in items:
                    if item.get("@type") == "Product":
                        if not product_data["Nome"]:
                           product_data["Nome"] = item.get("name")

                        if not product_data ["Immagine"]:
                            img = item.get("image")
                            product_data["Immagine"] = img[0] if isinstance(img, list) else img

                        offers = data.get("offers")
                        if isinstance(offers, list):
                            offers = offers[0]
                        if isinstance(offers, dict):
                            product_data["Prezzo"] = str(offers.get("price", "0.00"))
                        break
            except:
                pass

        if not product_data["Immagine"]:
            og_img = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
            if og_img:
                product_data["Immagine"] = og_img.get("content")
            else:
                img_tag = soup.select_one('img[class*="product-image"], img[class*="main-image"], .product-gallery img')
                if img_tag:
                    product_data["Immagine"] = img_tag.get("data-src") or img_tag.get("src")

        if product_data["Immagine"] and product_data["Immagine"].startswith('/'):
            product_data["Immagine"] = "https://www.pinalli.it" + product_data["Immagine"]

        # Fallback meta
        if product_data["Prezzo"] == "0.00":
            meta_price = soup.select_one('meta[property="product:price:amount"]')
            if meta_price:
                product_data["Prezzo"] = meta_price.get("content")

        if not product_data["Nome"]:
            h1 = soup.find("h1")
            if h1:
                product_data["Nome"] = h1.get_text(strip=True)

        # Regex fallback prezzo
        if product_data["Prezzo"] == "0.00":
            match = re.search(r'"price":\s*(\d+\.?\d*)', resp_prod.text)
            if match:
                product_data["Prezzo"] = match.group(1)

        if product_data["Nome"] and product_data["Prezzo"] != "0.00":
            product_data["Prezzo"] = product_data["Prezzo"].replace(",", ".")
            return product_data

    except Exception as e:
        print(f"PINALLI: Errore prodotto {url}: {e}")

    return None

def scarica_e_salva_pinalli(query):
    pulita_query = clean_query(query)
    print(f"PINALLI: Ricerca avanzata per: '{pulita_query}' ---")

    session = requests.Session()
    dati_estratti = []

    try:
        url_ricerca = f"https://www.pinalli.it/search?query={urllib.parse.quote(pulita_query)}"
        resp_search = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        if resp_search.status_code != 200:
            print("PINALLI: Errore pagina ricerca")
            return "ERRORE_SEARCH"

        soup_search = BeautifulSoup(resp_search.text, "lxml")
        raw_links = soup_search.find_all("a", href=re.compile(r"/products/"))

        urls_to_visit = []
        seen = set()

        for a in raw_links:
            href = a.get("href")
            if not href or href in seen:
                continue
            if "gift-card" in href or "campioncino" in href:
                continue

            seen.add(href)
            full_url = f"https://www.pinalli.it{href}"
            urls_to_visit.append(full_url)

        if not urls_to_visit:
            print("PINALLI: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"PINALLI: Trovati {len(urls_to_visit)} prodotti. Download parallelo...")

        with ThreadPoolExecutor(max_workers=6) as executor:
            futures = [
                executor.submit(analizza_prodotto, session, url)
                for url in urls_to_visit
            ]

            for future in as_completed(futures):
                result = future.result()
                if result:
                    dati_estratti.append(result)

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_pinalli.json")

        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)

        print(f"PINALLI: SUCCESS! Salvati {len(dati_estratti)} prodotti")
        return "SUCCESS"

    except Exception as e:
        print(f"PINALLI: Errore critico: {e}")
        return "ERRORE"

def clean_query(query):
    query = re.sub(r'\b\d+\s*(ml|gr|g|fl\.?\s*oz|oz)\b', '', query, flags=re.IGNORECASE)
    parole_inutili = ['vapo', 'vaporisateur', 'spray', 'natural', 'profumo', 'eau de toilette', 'edt', 'edp', 'eau de parfum', 'mascara', '-', 'extra', 'volume']
    for parola in parole_inutili:
        query = re.sub(rf'\b{parola}\b', '', query, flags=re.IGNORECASE)
    query = re.sub(r'[^\w\s]', ' ', query)
    query = " ".join(query.split())
    
    # 4. Opzionale: Prendi solo le prime 4-5 parole (spesso Brand + Linea)
    parole = query.split()
    if len(parole) > 5:
        query = " ".join(parole[:5])
        
    return query.strip()
if __name__ == "__main__":
    scarica_e_salva_pinalli("Versace Eros")