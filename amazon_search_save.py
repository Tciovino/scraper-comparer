import requests
from bs4 import BeautifulSoup
import json
import os

def scarica_e_salva_amazon(query):
    
    I_TUOI_COOKIE = "session-id=523-6859271-3252233; session-id-time=2082787201l; i18n-prefs=EUR; lc-acbit=it_IT; ubid-acbit=258-7826933-0292032; rx=AQD+UnyaqFasU2aWNVJW4y8Kwag=@AZfDeGk=; session-token=D4Vok0RawIf40AHE6+m0FiSaEiXeL6+O8fjKtfEeWEvJPycy2B5WbfOeFmKDJnVOND9KEC06j4uQuIgHq4xfKTtCD0yFSTup3qoF7ngy22eZlB0zA/AI+p3GwRPjaLSviA5LmTS2G9lPG1EqdddjsEKRO9DUt3eiQwDRoKmDZ/aY7sYpBO6mu/PIAXlGzcxSFaNmN2IedmzDnDtQU650F/TP63kI6ObzvA9UN9+78eT3rUJX7kvFFLyh5orBAeEhWwRkm76ANrmqpEmtPM56g2mmXtD/qibdyJCQJrssttcGWp6f650/ZIYMsFhcnmZq9j8wjoc49vZkmNDEOVA82c90hgTBcpBm; rxc=AGQ81hf1Ske8B8Fc1os; csm-hit=tb:JJW1Q8FW2Q65TGRJV4AF+s-NX5YWFF9BTTHXE3SG4C9|1769532706954&t:1769532706954&adb:adblk_yes" 

    url_ricerca = f"https://www.amazon.it/s?k={query.replace(' ', '+')}"
    
    headers = {
        'authority': 'www.amazon.it',
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'accept-language': 'it-IT,it;q=0.9',
        'cache-control': 'max-age=0',
        'device-memory': '8',
        'rtt': '50',
        'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36',
        'cookie': I_TUOI_COOKIE 
    }

    try:
        print(f"Richiesta in corso per: {query}...")
        response = requests.get(url_ricerca, headers=headers, timeout=15)

        # Salviamo SEMPRE la pagina per vedere cosa succede
        os.makedirs("temp", exist_ok=True)
        with open("temp/debug_amazon.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        if response.status_code != 200:
            return "BLOCCO_IP"

        if "api-services-support@amazon.com" in response.text:
            return "CAPTCHA_O_VUOTO"

        soup = BeautifulSoup(response.text, "lxml")
        
        # --- STRATEGIA MULTI-SELETTORE ---
        # Proviamo diversi modi per trovare i prodotti
        possibili_selettori = [
            'div[data-component-type="s-search-result"]', # Standard
            'div.s-result-item[data-asin]',                # Generico con ASIN
            'div.sg-col-4-of-12',                          # Griglia
            'div.s-card-container'                         # Schede
        ]
        
        results = []
        selettore_usato = ""
        
        for selettore in possibili_selettori:
            temp_results = soup.select(selettore)
            # Filtriamo quelli che hanno effettivamente un ASIN (per evitare banner pubblicitari vuoti)
            validi = [r for r in temp_results if r.get('data-asin') and not r.get('data-asin').startswith('B000')] # Filtro semplice
            
            if len(validi) > 2: # Se ne troviamo almeno 3, il selettore è buono
                results = validi
                selettore_usato = selettore
                print(f"AMAZON: Prodotti trovati usando il selettore: {selettore}")
                break
        
        if not results:
            print("Nessun selettore ha funzionato. Controlla temp/debug_amazon.html")
            return "CAPTCHA_O_VUOTO"

        dati_estratti = []

        for item in results:
            try:
                # Titolo (Proviamo diversi percorsi)
                h2 = item.select_one('h2 a span') or item.select_one('.a-color-base.a-text-normal')
                if not h2: continue
                title = h2.text.strip()

                # Prezzo
                price_whole = item.select_one('.a-price-whole')
                price_fraction = item.select_one('.a-price-fraction')
                
                if price_whole:
                    p_text = price_whole.text.replace(',', '').replace('.', '')
                    frac = price_fraction.text if price_fraction else "00"
                    price = f"{p_text}.{frac}"
                else:
                    price = "0.00"

                # Link e Immagine
                link_tag = item.select_one('h2 a') or item.select_one('a.a-link-normal')
                link = "https://www.amazon.it" + link_tag['href'] if link_tag else ""
                
                img_tag = item.select_one('img.s-image')
                img = img_tag['src'] if img_tag else ""
                
                asin = item.get('data-asin')

                # Salviamo solo se ha un nome e un prezzo o immagine
                if title and (price != "0.00"):
                    dati_estratti.append({
                        "ASIN": asin,
                        "Nome_Amazon": title,
                        "Prezzo": price,
                        "Immagine": img,
                        "URL": link
                    })

            except Exception as e:
                continue

        # Salvataggio JSON
        path_json = os.path.join("temp", "ricerca_amazon.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)
            
        print(f"AMAZON: Successo! {len(dati_estratti)} prodotti salvati.")
        return "SUCCESS"

    except Exception as e:
        print(f"AMAZON: Errore tecnico: {e}")
        return "ERRORE"

if __name__ == "__main__":
    scarica_e_salva_amazon("Sostituisci con la tua query di test")