from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_naima(query):
    query_url = query.replace(" ", "+")
    url_ricerca = f"https://naima.it/search?q={query_url}"
    
    try:
        print(f"NAIMA: Inizio ricerca per: '{query}'")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_naima.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"NAIMA: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        products = soup.select('li.grid__item') # PRODOTTI
        
        if not products:
            print(f"NAIMA: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"NAIMA: Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:

                # 1. ID e Nome                
                nome_tag = item.select_one("div.card__content a.full-unstyled-link")
                if not nome_tag or not nome_tag.get_text(strip=True):
                    nome_tag = item.select(".card__content h3.card__heading a")[-1]
                nome = nome_tag.get_text(strip=True)
                
                category_tag = item.select_one("div.box-tipologia-prodotto span.caption-with-letter-spacing2")
                category = category_tag.get_text(strip=True)

                full_title = f"{nome} {category}"

                id_prod = nome_tag.get('id').split("--", 1)[1]
                # 2. Prezzo
                prezzo_tag = item.select_one("div.price__regular span.price-item")
                prezzo = prezzo_tag.get_text(strip=True).replace("€", "").replace(",", ".").strip()

                # 3. URL
                url = f"https://naima.it{nome_tag.get('href')}"

                # 4. Immagine
                img_tag = item.select_one("div.card__media img")
                img = f"https:{img_tag.get('src')}"

                if full_title and prezzo != "0.00":
                    dati_estratti.append({
                        "ID": id_prod,
                        "Nome": full_title,
                        "Prezzo": prezzo,
                        "URL": url,
                        "Immagine": img,
                        "Sito": "NAIMA"
                    })

            except Exception as e:
                print(f"NAIMA: Errore nel parsing di un prodotto: {e}")
                continue

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_naima.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"NAIMA: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"NAIMA: Errore durante la richiesta: {e}")
        return "ERRORE_CONNESSIONE"
    
if __name__ == "__main__":
    scarica_e_salva_naima("ck one")