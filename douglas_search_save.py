from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os
import re

def scarica_e_salva_douglas(query):

    url_ricerca = f"https://www.douglas.it/it/search?q={query.replace(' ', '%20')}"
    
    try:
        print(f"DOUGLAS: Inizio ricerca per: '{query}' ---")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_douglas.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"DOUGLAS: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        
        products = soup.select('a[data-testid="main-link"]')
        
        if not products:
            print(f"DOUGLAS: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"DOUGLAS: Trovati {len(products)} prodottI. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:
                # 1. Link e ID
                href = item.get('href', '')
                link = f"https://www.douglas.it{href}"

                match_id = re.search(r'/p/(\d+)', href)
                product_id = match_id.group(1) if match_id else ""

                # 2. Marca, Linea e Categoria
                brand_tag = item.select_one('.top-brand')
                line_tag = item.select_one('.brand-line')
                cat_tag = item.select_one('.category')
                name_tag = item.select_one('.name')
                brand = brand_tag.get_text(strip=True) if brand_tag else ""
                line = line_tag.get_text(strip=True) if line_tag else ""
                category = cat_tag.get_text(strip=True) if cat_tag else ""
                name = name_tag.get_text(strip=True) if name_tag else ""

                # Costruiamo un nome completo e leggibile
                full_title = f"{brand} {line} {name} {category}".strip()

                # 3. Prezzo
                price_tag = item.select_one('[data-testid="price-type-discount"]')

                if not price_tag:
                    price_tag = item.select_one('[data-testid="price-type-discount-color"]')
                
                if not price_tag:
                    price_tag = item.select_one('[data-testid="price-type-standard"]') 
                
                if not price_tag:
                     price_tag = item.select_one('[data-testid="price-type-current"]')

                price = "0.00"
                if price_tag:
                    raw_price = price_tag.get_text(strip=True)
                    clean_price = raw_price.replace("U+00a0", "").replace("€", "").strip()
                    price = clean_price

                # 4. Immagine
                img_tag = item.find('img')
                img = ""
                if img_tag:
                    img = img_tag.get('src', '')

                if full_title and price != "0.00":
                    dati_estratti.append({
                        "ID": product_id,
                        "Nome": full_title,
                        "Prezzo": price,
                        "URL": link,
                        "Immagine": img,
                        "Sito": "Douglas"
                    })

            except Exception as e:
                continue

        path_json = os.path.join("temp", "ricerca_douglas.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"DOUGLAS: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json} ---")
        return "SUCCESS"

    except Exception as e:
        print(f"DOUGLAS: Errore critico: {e}")
        return "ERRORE"

if __name__ == "__main__":
    scarica_e_salva_douglas("Versace Eros")