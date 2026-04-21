from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_ethos(query):
    query_url = query.replace(" ", "+")
    url_ricerca = f"https://www.ethos.it/?s={query_url}"
    
    try:
        print(f"ETHOS: Inizio ricerca per: '{query}'")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(url_ricerca, timeout=60000)
            page.mouse.wheel(0, 3000)
            try:
                page.wait_for_selector('.catalog__item.product', timeout=15000)
            except Exception as e:
                print(f"ETHOS: Nessun prodotto trovato.")
                return "VUOTO"

            html = page.content()
            browser.close()

        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_ethos.html", "w", encoding="utf-8") as f:
            f.write(html)

        soup = BeautifulSoup(html, "lxml")

        products = soup.select('.catalog__item.product')
        if not products:
            print(f"ETHOS: Nessun prodotto trovato.")
            return "VUOTO"

        print(f"ETHOS: Trovati {len(products)} prodotti. Elaborazione...")
        
        dati_estratti = []

        for p in products:
            try:
                id_prod = p.get('data-product-id')
                name = p.select_one('h2 a').get_text(strip=True)
                price_tag = p.select_one('.price .woocommerce-Price-amount').get_text(strip=True)
                price = price_tag.replace("€", "").replace(",", ".")
                link = p.select_one('h2 a')['href']
                img = p.select_one('img')['src']
                if name and price != "0.00":
                    dati_estratti.append({
                    "ID": id_prod,
                    "Nome": name,
                    "Prezzo": price,
                    "URL": link,
                    "Immagine": img,
                    "Sito": "Ethos"
                })
            except Exception as e:
                print("ETHOS: Nessun prodotto trovato")

        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_ethos.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"ETHOS: SUCCESS! Salvati {len(dati_estratti)} prodotti in {path_json}")
        return "SUCCESS"

    except Exception as e:
        print(f"ETHOS: Errore durante la richiesta: {e}")
        return "ERRORE_CONNESSIONE"
    
if __name__ == "__main__":
    scarica_e_salva_ethos("ck one")