import requests
import json
import os

def scarica_e_salva_capellopoint(query):
    print(f"CAPELLOPOINT: Ricerca API per: '{query}'")
    
    api_url = "https://api.clerk.io/v2/search/search"
    
    payload_dict = {
        "query": query,
        "clerk-content-id": 2,
        "no_design": True,
        "template": "search-page",
        "key": "6RC7yBQXDDk5umNKdCAOD4p59pmMfjxL",
        "visitor": "auto"
    }

    params = {
        "payload": json.dumps(payload_dict),
        "key": "6RC7yBQXDDk5umNKdCAOD4p59pmMfjxL"
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Origin": "https://www.capellopoint.it",
        "Referer": "https://www.capellopoint.it/"
    }

    try:
        response = requests.get(api_url, params=params, headers=headers, timeout=15)
        data = response.json()

        # Capello Point restituisce gli ID in 'result' e i dati in 'product_data'
        prodotti_dettagli = data.get("product_data", [])
        
        if not prodotti_dettagli:
            # Fallback se i dati fossero invece direttamente in 'result'
            risultati_raw = data.get("result", [])
            if risultati_raw and isinstance(risultati_raw[0], dict):
                prodotti_dettagli = risultati_raw
            else:
                print("CAPELLOPOINT: Nessun dettaglio prodotto trovato.")
                return "VUOTO"

        dati_estratti = []
        for p in prodotti_dettagli:
            # Ora p è sicuramente un dizionario, non un intero
            dati_estratti.append({
                "ID": p.get("id"),
                "Nome": p.get("name"),
                "Prezzo": str(p.get("price", "0")).replace(",", "."),
                "URL": p.get("url"),
                "Immagine": p.get("image"),
                "Brand": p.get("brand", "N/A")
            })

        # Salvataggio
        os.makedirs("temp", exist_ok=True)
        path_json = os.path.join("temp", "ricerca_capellopoint.json")
        with open(path_json, "w", encoding="utf-8") as f:
            json.dump(dati_estratti, f, indent=4, ensure_ascii=False)

        print(f"CAPELLOPOINT: SUCCESS! Salvati {len(dati_estratti)} prodotti ---")
            
        return "SUCCESS"

    except Exception as e:
        print(f"CAPELLOPOINT: Errore: {e}")
        return "ERRORE"

if __name__ == "__main__":
    scarica_e_salva_capellopoint("parlux")