from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_marionnaud(query):
    query_url = query.replace(" ", "%20")
    url_ricerca = f"https://www.marionnaud.it/search/{query_url}"
    
    try:
        print(f"MARIONNAUD: Inizio ricerca per: '{query}'")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_marionnaud.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"MARIONNAUD: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        products = soup.select('div.product-list-item-container') 
        
        if not products:
            print(f"MARIONNAUD: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"MARIONNAUD: Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:
                brand = item.select_one('.product-list-item__brand')
                brand_text = brand.text.strip() if brand else ""
                
                prod_range = item.select_one('.product-list-item__range')
                range_text = prod_range.text.strip() if prod_range else ""
                
                name = item.select_one('.product-list-item__name')
                name_text = name.text.strip() if name else ""
                
                # Combine them into a single title and remove excess whitespace
                full_title = f"{brand_text} {range_text} {name_text}".strip()
                full_title = ' '.join(full_title.split())

                # 3. URL & ID (Extracting URL first to get the ID from it)
                link_elem = item.select_one('a.product-list-item__link')
                url = ""
                id_prod = "N/A"
                if link_elem and link_elem.has_attr('href'):
                    url = "https://www.marionnaud.it" + link_elem['href']
                    # The ID is typically the last part of the URL (e.g., BP_134654)
                    id_prod = link_elem['href'].split('/')[-1]

                # 2. Prezzo
                price_elem = item.select_one('.price__default-value')
                prezzo = "0.00"
                if price_elem:
                    # Extracts "20,93 €", removes the euro symbol and spaces
                    prezzo = price_elem.text.replace('€', '').strip()

                # 4. Immagine
                img_elem = item.select_one('.product-list-item__image-container img')
                immagine = ""
                if img_elem and img_elem.has_attr('src'):
                    immagine = img_elem['src']
                
                if full_title and prezzo != "0.00":
                    dati_estratti.append({
                        "ID": id_prod,
                        "Nome": full_title,
                        "Prezzo": prezzo,
                        "URL": url,
                        "Immagine": immagine,
                        "Sito": "Marionnaud"
                    })

            except Exception as e:
                print(f"MARIONNAUD: Errore nel parsing di un prodotto: {e}")
                continue

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_marionnaud.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"MARIONNAUD: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"MARIONNAUD: Errore durante la richiesta: {e}")
        return "ERRORE_CONNESSIONE"
    
if __name__ == "__main__":
    scarica_e_salva_marionnaud("mytoyboy")