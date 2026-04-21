from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_echarme(query):
    query_url = query.replace(" ", "+")
    url_ricerca = f"https://www.echarme.it/search?q={query_url}"
    
    try:
        print(f"ECHARME: Inizio ricerca per: '{query}'")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_echarme.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"ECHARME: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        products = soup.select('.product-card') # PRODOTTI
        
        if not products:
            print(f"ECHARME: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"ECHARME: Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:

                # 1. ID e Nome
                id_prod = item.get('data-product-id')
                
                title_tag = item.select_one('div.product-grid-view-zoom-out--details')
                title = title_tag.select_one('h3.h4')
                full_title = title.get_text(strip=True)

                # 2. Prezzo
                prezzo_tag = item.select_one('span.price')
                prezzo = prezzo_tag.get_text(strip=True).replace("€", "").replace(",", ".")

                # 3. URL
                url_tag = item.select_one('a.contents')
                url = f"https://www.echarme.it {url_tag.get('href')}"

                # 4. Immagine
                img_tag = item.select_one('img')
                immagine = img_tag.get('src') if img_tag else ""
                immagine_full = f"https:{immagine}" if immagine != "" else ""

                if full_title and prezzo != "0.00":
                    dati_estratti.append({
                        "ID": id_prod,
                        "Nome": full_title,
                        "Prezzo": prezzo,
                        "URL": url,
                        "Immagine": immagine_full,
                        "Sito": "ECHARME"
                    })

            except Exception as e:
                print(f"ECHARME: Errore nel parsing di un prodotto: {e}")
                continue

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_echarme.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"ECHARME: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"ECHARME: Errore durante la richiesta: {e}")
        return "ERRORE_CONNESSIONE"
    
if __name__ == "__main__":
    scarica_e_salva_echarme("mytoyboy")