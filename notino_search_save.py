from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_notino(query):
    
    url_ricerca = f"https://www.notino.it/search.asp?exps={query.replace(' ', '+')}"
    
    try:
        print(f"NOTINO: Inizio ricerca per: '{query}' ---")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        # Debug: salviamo l'HTML
        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_notino.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        
        products = soup.select('div[data-testid="product-container"]')
        
        if not products:
            print(f"NOTINO: Nessun prodotto trovato nel container.")
            # Fallback: a volte notino cambia layout se rileva traffico strano
            # Proviamo a stampare il titolo della pagina per capire dove siamo
            print(f"NOTINO: Titolo pagina scaricata: {soup.title.string if soup.title else 'Nessun titolo'}")
            return "VUOTO"

        print(f"NOTINO: Trovati {len(products)} prodotti. Estraggo i dati...")
        
        dati_estratti = []

        for item in products:
            try:
                # 1. Marca, Nome, Variante
                brand_tag = item.select_one('[data-testid="product-tile-brand"]')
                name_tag = item.select_one('[data-testid="product-tile-name"]')
                variant_tag = item.select_one('[data-testid="product-tile-variant-name"]')

                brand = brand_tag.get_text(strip=True) if brand_tag else ""
                name = name_tag.get_text(strip=True) if name_tag else ""
                variant = variant_tag.get_text(strip=True) if variant_tag else ""
                
                full_title = f"{brand} {name} {variant}".strip()

                # 2. Prezzo
                price_tag = item.select_one('[data-testid="price-component"]')
                price = "0.00"
                if price_tag:
                    price = price_tag.get_text(strip=True).replace(',', '.')
                
                # 3. Link e ID
                link_tag = item.find('a')
                link = ""
                product_id = ""
                
                if link_tag and link_tag.has_attr('href'):
                    href = link_tag['href']
                    link = "https://www.notino.it" + href if href.startswith('/') else href
                    
                    # ID
                    product_id = item.get('data-product')
                    if not product_id:
                        parts = href.split('/')
                        product_id = parts[-2] if parts[-1] == "" else parts[-1]

                # 4. Immagine
                img_tag = item.find('img')
                img = img_tag.get('src') if img_tag else ""

                if full_title:
                    dati_estratti.append({
                        "ID": product_id,
                        "Nome": full_title,
                        "Prezzo": price,
                        "URL": link,
                        "Immagine": img
                    })

            except Exception as e:
                continue

        # Salvataggio
        path_json = os.path.join("temp", "ricerca_notino.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"NOTINO: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        
        return "SUCCESS"

    except Exception as e:
        print(f"NOTINO: Errore critico: {e}")
        return "ERRORE"

if __name__ == "__main__":
    scarica_e_salva_notino("Sostituisci con la tua query di test")