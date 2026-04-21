from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import os
import re

def scarica_e_salva_hairgallery(query):

    query = query.split()[0]

    url_ricerca = f"https://www.hair-gallery.it/search&search={query.replace(' ', '-')}"
    
    try:
        print(f"HAIRGALLERY: Inizio ricerca per: '{query}' ---")
        
        session = requests.Session()
        response = session.get(url_ricerca, impersonate="chrome120", timeout=20)

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_hairgallery.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            print(f"HAIRGALLERY: Errore connessione. Status Code: {response.status_code}")
            return "ERRORE_GENERICO"

        soup = BeautifulSoup(response.text, "lxml")
        products = soup.select('div.product-block-inner')
        
        if not products:
            print(f"HAIRGALLERY: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"HAIRGALLERY:Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for item in products:
            try:
                # 1. Estrazione ID
                # Cerchiamo il link che contiene "addToWishList"
                wishlist_link = item.find('a', onclick=re.compile(r"addToWishList"))
                product_id = "N/A"
                
                if wishlist_link:
                    match = re.search(r"addToWishList\('(\d+)'\)", wishlist_link['onclick'])
                    if match:
                        product_id = match.group(1)
                
                # Fallback:proviamo a cercare nel link Google Analytics
                if product_id == "N/A":
                     ga_link = item.find('a', onclick=re.compile(r"GAClick"))
                     if ga_link:
                         parts = ga_link['onclick'].split(',')
                         if len(parts) > 1:
                             product_id = parts[1].replace("'", "").strip()

                # 2. URL e Pulizia
                link_tag = item.find('h2', class_='name').find('a')
                if link_tag:
                    raw_link = link_tag['href']
                    link = raw_link.split('?')[0]
                else:
                    link = ""

                # 3. Marca e Nome
                brand_tag = item.find('div', class_='product-meta').find('h3')
                brand = brand_tag.text.strip() if brand_tag else ""
                
                name_tag = item.find('h2', class_='name')
                name = name_tag.text.strip() if name_tag else ""
                
                full_title = f"{brand} {name}".strip()

                # 4. Prezzo
                price = "0.00"
                price_container = item.find('div', class_='price')
                
                if price_container:
                    price_new = price_container.find('span', class_='price-new')
                    if price_new:
                        price = price_new.get_text(strip=True)
                    else:
                        price = price_container.get_text(strip=True).split('€')[0]
                    price = price.replace("€", "").replace(",", ".").strip()

                # 5. Immagine
                img_obj = item.find('div', class_='image').find('img')
                img_tag = img_obj['src'] if img_obj else ""
                
                # Aggiungiamo alla lista solo se abbiamo dati validi essenziali
                if full_title and (price != "0.00"):
                    dati_estratti.append({
                        "ID": product_id,
                        "Nome": full_title,
                        "Prezzo": price,
                        "URL": link,
                        "Immagine": img_tag,
                    })

            except Exception as e:
                print(f"HAIRGALLERY: Errore su un prodotto: {e}")
                continue

        # Salvataggio
        path_json = os.path.join("temp", "ricerca_hairgallery.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"HAIRGALLERY: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"HAIRGALLERY: Errore critico: {e}")
        return "ERRORE"

if __name__ == "__main__":
    scarica_e_salva_hairgallery("kerastase")