from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_sephora(query):
    query_url = query.replace(" ", "+")
    url_ricerca = f"https://www.sephora.it/cerca/?q={query_url}"
    
    try:
        print(f"SEPHORA: Inizio ricerca per: '{query}'")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_sephora.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"SEPHORA: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        products = soup.select('li.grid-tile') 
        
        if not products:
            print(f"SEPHORA: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"SEPHORA: Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:
                tile = item.select_one('div.product-tile')
                if not tile:
                    continue
                json_raw = tile.get('data-tcproduct', '{}')
                data = json.loads(json_raw)

                # 1. ID e Nome
                id_prod = data.get('product_sku', '')
                marca = data.get('product_brand', '').upper()
                nome_base = data.get('product_pid_name', '')
                full_title = f"{marca} {nome_base}".strip()

                # 2. Prezzo
                prezzo = data.get('product_price_ati', '0.00')

                # 3. URL
                url = data.get('product_url_page', '')

                # 4. Immagine
                img_tag = item.select_one('img.product-first-img')
                immagine = img_tag.get('src', '') if img_tag else ""

                if full_title and prezzo != "0.00":
                    dati_estratti.append({
                        "ID": id_prod,
                        "Nome": full_title,
                        "Prezzo": prezzo,
                        "URL": url,
                        "Immagine": immagine,
                        "Sito": "Sephora"
                    })

            except Exception as e:
                print(f"SEPHORA: Errore nel parsing di un prodotto: {e}")
                continue

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_sephora.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"SEPHORA: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"SEPHORA: Errore durante la richiesta: {e}")
        return "ERRORE_CONNESSIONE"
    
if __name__ == "__main__":
    scarica_e_salva_sephora("ck one")