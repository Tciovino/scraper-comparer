from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os
import re

def scarica_e_salva_ditano(query):
    query_url = query.replace(" ", "+")
    url_ricerca = f"https://ditano.com/search?q={query_url}"
    
    try:
        print(f"DITANO: Inizio ricerca per: '{query}'")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_ditano.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"DITANO: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        products = soup.select('li.grid__item') #SELETTORE X PRODOTTO
        
        if not products:
            print(f"DITANO: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"DITANO: Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:
                # 1. Titolo
                brand_elem = item.select_one('.caption-with-letter-spacing')
                brand = brand_elem.get_text(strip=True) if brand_elem else ""
                
                
                # 3. URL & ID 
                link_elem = item.select_one('.card__heading a')
                url = ""
                id_prod = "N/A"
                if link_elem and link_elem.has_attr('href'):
                    url = "https://ditano.com" + link_elem['href']
                    name_elem = url.split('/')[-1].split('?')[0]

                if link_elem.has_attr('id'):
                    id_prod = link_elem['id'].split('--')[-1]

                name = name_elem.replace("-", " ").strip() if name_elem else ""
                full_title = f"{brand} {name}".strip()
                # 2. Prezzo
                price_elem = item.select_one('.price-item--sale') or item.select_one('.price-item--regular')
                prezzo = "0.00"
                if price_elem:
                    prezzo = price_elem.get_text(strip=True).replace("€", "").replace("da", "").strip()

                # 4. Immagine
                img_elem = item.select_one('.card__media img')
                immagine = ""
                if img_elem:
                    immagine = img_elem.get('src') or img_elem.get('data-src') or ""
                    if immagine and immagine.startswith("//"):
                        immagine = "https:" + immagine
                
                if full_title and prezzo != "0.00":
                    dati_estratti.append({
                        "ID": id_prod,
                        "Nome": full_title,
                        "Prezzo": prezzo,
                        "URL": url,
                        "Immagine": immagine,
                        "Sito": "Ditano"
                    })

            except Exception as e:
                print(f"DITANO: Errore nel parsing di un prodotto: {e}")
                continue

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_ditano.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"DITANO: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"DITANO: Errore durante la richiesta: {e}")
        return "ERRORE_CONNESSIONE"
    
def clean_query(query):
    query = re.sub(r'\b\d+\s*(ml|gr|g|fl\.?\s*oz|oz)\b', '', query, flags=re.IGNORECASE)
    parole_inutili = ['vapo', 'vaporisateur', 'spray', 'natural', 'profumo', 'eau de toilette', 'edt', 'edp', 'eau de parfum', 'mascara', '-', 'extra', 'volume']
    for parola in parole_inutili:
        query = re.sub(rf'\b{parola}\b', '', query, flags=re.IGNORECASE)
    query = re.sub(r'[^\w\s]', ' ', query)
    query = " ".join(query.split())
    return query.strip()

if __name__ == "__main__":
    scarica_e_salva_ditano("mytoyboy")