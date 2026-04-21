import sys
import customtkinter as ctk
import json
from dotenv import load_dotenv
import os
import webbrowser
import requests
import pandas as pd
from PIL import Image
from io import BytesIO
from thefuzz import fuzz, process
from amazon_search_save import scarica_e_salva_amazon
from notino_search_save import scarica_e_salva_notino
from pinalli_search_save import scarica_e_salva_pinalli
from douglas_search_save import scarica_e_salva_douglas
from hairgallery_search_save import scarica_e_salva_hairgallery
from capellopoint_search_save import scarica_e_salva_capellopoint
from sephora_search_save import scarica_e_salva_sephora
from marionnaud_search_save import scarica_e_salva_marionnaud
from ditano_search_save import scarica_e_salva_ditano
from echarme_search_save import scarica_e_salva_echarme
from ethos_search_save import scarica_e_salva_ethos
from naima_search_save import scarica_e_salva_naima
import threading
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import re
import time

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

if getattr(sys, 'frozen', False):
    basedir = os.path.dirname(sys.executable)
else:
    basedir = os.path.dirname(os.path.abspath(__file__))
dotenv_path = os.path.join(basedir, '.env')
load_dotenv(dotenv_path)

class AppConfronto(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Comparatore Prezzi: Listino Interno vs Concorrenti")
        self.geometry("1200x800") 
        
        self.prodotto_nostro_selezionato = None
        self.listino_df = self.carica_listino_cache()
        self.caricamento_in_corso = True
        self.usa_listino = True
        self.mappe_attuali = {}

        threading.Thread(target=self.sincronizza_prestashop, daemon=True).start()

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # 1. Intestazione
        self.header = ctk.CTkLabel(self, text="COMPARATORE DI PREZZI", font=("Roboto", 24, "bold"))
        self.header.grid(row=0, column=0, columnspan=2, pady=5)

        # 2. Area Ricerca
        self.search_frame = ctk.CTkFrame(self)
        self.search_frame.grid(row=1, column=0, columnspan=2, padx=20, pady=5, sticky="ew")
        self.search_frame.grid_columnconfigure(0, weight=1)
        
        self.var_usa_listino = ctk.BooleanVar(value=self.usa_listino)

        self.box_listino = ctk.CTkCheckBox(
            self.search_frame,
            text="Ricerca interna",
            fg_color="#106bf3",
            hover_color="#ffffff",
            command=self.toggle_listino,
            width=25,
            height=25,
            variable=self.var_usa_listino,
            onvalue=True,
            offvalue=False
        )
        self.box_listino.grid(row=0, column=0, padx=(10, 5), pady=5, sticky="w")

        self.search_container = ctk.CTkFrame(self.search_frame, fg_color="transparent")
        self.search_container.grid(row=0, column=0, padx=10, pady=5)
        self.search_container.grid_columnconfigure(0, weight=1)
        
        self.entry_nome = ctk.CTkEntry(self.search_container, placeholder_text="Inserisci Nome Prodotto o Riferimento/SKU...", height=40, width=400)
        self.entry_nome.grid(row=0, column=0, padx=10, pady=5, sticky="ew")
        
        self.btn_cerca = ctk.CTkButton(
            self.search_container, 
            text="CERCA",
            font=("Roboto", 16, "bold"),
            width=25,
            height=25,
            corner_radius=25,
            fg_color="#106bf3",
            hover_color="#ffffff",
            command=lambda: self.esegui_ricerca()
        )
        self.btn_cerca.grid(row=0, column=1, padx=10, pady=5)
        self.entry_nome.bind("<Return>", self.esegui_ricerca)

        self.file_settings = "data/setting_siti.json"
        self.lista_nomi_siti = [
            "Amazon", "Notino", "Pinalli", "Douglas",
            "Hairgallery", "Capellopoint", "Sephora",
            "Marionnaud", "Ditano", "Echarme", "Ethos",
            "Naima"
        ]
        self.vars_siti = {}
        self.carica_impostazioni()

        self.btn_tendina_filtri = ctk.CTkButton(
            self.search_frame, text="⚙", fg_color="#106bf3", hover_color="#ffffff",
            command = self.open_menu
        )
        self.btn_tendina_filtri.grid(row=0, column=2, padx=(0,10), pady=5)

        # Area Visualizzazione
        
        self.frame_visualizzazione = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_visualizzazione.grid(row=2, column=0, columnspan=2, rowspan=2, padx=10, pady=10, sticky="nsew")
        self.frame_visualizzazione.grid_columnconfigure(0, weight=1)
        self.frame_visualizzazione.grid_columnconfigure(1, weight=2)
        self.frame_visualizzazione.grid_rowconfigure(0, weight=1)
        self.frame_visualizzazione.grid_rowconfigure(1, weight=1)

        self.frame_nostro = ctk.CTkFrame(self.frame_visualizzazione, fg_color=("#D0D0D0", "#2B2B2B")) 
        self.frame_nostro.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        self.lbl_nostro_titolo = ctk.CTkLabel(self.frame_nostro, text="IL TUO PRODOTTO", font=("Roboto", 18, "bold"), text_color="#3498db")
        self.lbl_nostro_titolo.pack(pady=0)
        
        self.container_nostro = ctk.CTkFrame(self.frame_nostro, fg_color="transparent")
        self.container_nostro.pack(fill="both", expand=True, padx=5, pady=5)

        self.frame_dati = ctk.CTkFrame(self.frame_visualizzazione, fg_color=("#D0D0D0", "#2B2B2B"))
        self.frame_dati.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

        self.lbl_dati = ctk.CTkLabel(self.frame_dati, text="DATA MANAGER", font=("Roboto", 18, "bold"), text_color="#cc0000")
        self.lbl_dati.pack(pady=10)

        self.container_dati = ctk.CTkFrame(self.frame_dati, fg_color="transparent")
        self.container_dati.pack(fill="both", expand=True, padx=5, pady=5)

        self.frame_risultati = ctk.CTkFrame(self.frame_visualizzazione, fg_color=("#D0D0D0", "#2B2B2B"))
        self.frame_risultati.grid(row=0, column=1, rowspan=2, padx=10, pady=10, sticky="nsew")
        
        self.lbl_risultati = ctk.CTkLabel(self.frame_risultati, text="ANALISI DI MERCATO", font=("Roboto", 18, "bold"), text_color="#27ae60")
        self.lbl_risultati.pack(pady=10)

        self.scroll_risultati = ctk.CTkScrollableFrame(self.frame_risultati, fg_color="transparent")
        self.scroll_risultati.pack(fill="both", expand=True, padx=5, pady=5)

        self.frame_risultati.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        
        self.status_label = ctk.CTkLabel(self, text="Pronto.", text_color="gray")
        self.status_label.grid(row=4, column=0, columnspan=2, pady=10)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.is_closing = False
        self.thread_attivi = 0

        self.fig, self.ax = plt.subplots(figsize=(5, 3.5), dpi=100)
        self.fig.patch.set_facecolor('#2b2b2b')
        self.ax.set_facecolor('#2b2b2b')
        self.ax.tick_params(axis='both', colors='white')
        for spine in self.ax.spines.values(): spine.set_visible(False)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.container_dati)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.canvas.draw()

        self.toggle_listino()

    def fetch_con_retry(self, url, auth, params, max_tentativi=3, timeout=40):
        headers = {
            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        for tentativo in range(1, max_tentativi + 1):
            try:
                res = requests.get(url, auth=auth, params=params, headers=headers, timeout=timeout)
                if res.status_code == 200:
                    return res.json()
                else:
                    print(f"Errore Server {res.status_code} per {url}")
            except requests.exceptions.RequestException as e:
                print(f"Tentativo {tentativo}/{max_tentativi} fallito per {url} (Timeout/Rete).")

            if tentativo < max_tentativi:
                time.sleep(2)
        raise Exception(f"Impossibile recuperare i dati da {url} dopo {max_tentativi} tentativi.")

    def sincronizza_prestashop(self):
        if not os.path.exists("data"): os.makedirs("data")
        api_key = os.getenv("API_KEY_SITO")
        api_url = os.getenv("API_URL_SITO")
        base_url = api_url.split('/api')[0] + "/api"
        auth = (api_key, '')

        chunk_limit = 500 
        
        try:
            self.after(0, lambda: self.status_label.configure(text="Mappatura attributi...", text_color="orange"))
            mappa_nomi_attributi = {}
            offset_attr = 0
            chunk_attr = 200
            while True:
                params_o = {
                    'display': '[id,name]', 
                    'io_format': 'JSON',
                    'limit': f'{offset_attr},{chunk_attr}'
                }
                try:

                    data_o = self.fetch_con_retry(f"{base_url}/product_option_values", auth, params_o)
                    bloc_o = data_o.get('product_option_values', [])

                    if not bloc_o: break

                    for o in bloc_o:
                        o_id = str(o.get('id'))
                        o_name = o.get('name')
                        valore = o_name[0].get('value') if isinstance(o_name, list) else str(o_name)
                        mappa_nomi_attributi[o_id] = valore
                    
                    offset_attr += chunk_attr
                    if len(bloc_o) < chunk_attr: break
                except:
                    print(f"Salto blocco attributi per errore: {e}")
                    break

            mappa_varianti = {}
            mappa_info_varianti = {}
            offset = 0
            
            while True:
                self.after(0, lambda o=offset: self.status_label.configure(text=f"Analisi varianti: {o}...", text_color="orange"))
                params_c = {'display': 'full', 'io_format': 'JSON', 'limit': f'{offset},{chunk_limit}'}
                data_c = self.fetch_con_retry(f"{base_url}/combinations", auth, params_c)
                bloc_c = data_c.get('combinations', [])
                
                if not bloc_c: break
                
                for c in bloc_c:
                    p_id = str(c.get('id_product'))
                    c_id = str(c.get('id'))
                    
                    if p_id not in mappa_varianti: mappa_varianti[p_id] = []
                    mappa_varianti[p_id].append(c)

                    assoc = c.get('associations', {})
                    p_vals = assoc.get('product_option_values', [])
                    if isinstance(p_vals, dict): p_vals = [p_vals]
                    
                    nomi_attr = [mappa_nomi_attributi.get(str(v.get('id')), "") for v in p_vals]
                    stringa_formato = " ".join(filter(None, nomi_attr))
                    
                    img_list = assoc.get('images', [])
                    if isinstance(img_list, dict): img_list = [img_list]
                    first_img = str(img_list[0].get('id')) if img_list else None
                    
                    mappa_info_varianti[c_id] = {'formato': stringa_formato, 'img': first_img}
                
                offset += chunk_limit
                if len(bloc_c) < chunk_limit: break

            tutti_i_prodotti = []
            offset = 0
            while True:
                self.after(0, lambda o=offset: self.status_label.configure(text=f"Download prodotti: {o}...", text_color="orange"))
                params_p = {'display': '[id,name,price,ean13,reference,id_default_image]', 'io_format': 'JSON', 'limit': f'{offset},{chunk_limit}'}
                data_p = self.fetch_con_retry(f"{base_url}/products", auth, params_p)
                bloc_p = data_p.get('products', [])
                
                if not bloc_p: break
                tutti_i_prodotti.extend(bloc_p)
                offset += chunk_limit
                if len(bloc_p) < chunk_limit: break

            sconti_raw = []
            offset = 0
            while True:
                self.after(0, lambda o=offset: self.status_label.configure(text=f"Download sconti: {o}...", text_color="orange"))
                params_s = {'display': '[id_product,id_product_attribute,reduction,reduction_type]', 'io_format': 'JSON', 'limit': f'{offset},{chunk_limit}'}
                data_s = self.fetch_con_retry(f"{base_url}/specific_prices", auth, params_s)
                bloc_s = data_s.get('specific_prices', [])
                
                if not bloc_s: break
                sconti_raw.extend(bloc_s)
                offset += chunk_limit
                if len(bloc_s) < chunk_limit: break
                
            mappa_sconti = {f"{s['id_product']}-{s['id_product_attribute']}": s for s in sconti_raw}

            self.after(0, lambda: self.status_label.configure(text="Elaborazione listino...", text_color="orange"))
            lista_pulita = []
            for p in tutti_i_prodotti:
                p_id = str(p.get('id'))
                n_raw = p.get('name', '')
                nome_base = n_raw[0].get('value', 'Senza Nome') if isinstance(n_raw, list) and n_raw else str(n_raw)
                prezzo_padre = float(p.get('price', 0))
                def_img = str(p.get('id_default_image', '')).replace('[','').replace(']','')

                varianti = mappa_varianti.get(p_id, [])
                if not varianti:
                    url_img = f"{base_url}/images/products/{p_id}/{def_img}" if def_img else None
                    prezzo_f = self.calcola_prezzo_finale(p_id, "0", prezzo_padre, mappa_sconti)
                    lista_pulita.append({'ID': p_id, 'Nome': nome_base, 'EAN': str(p.get('ean13', '')), 'Prezzo': f"{prezzo_f:.2f} €", 'Riferimento': p.get('reference', ''), 'Immagine': url_img, 'URL': f"{os.getenv('SITO_WEB_URL')}/index.php?id_product={p_id}&controller=product"})
                else:
                    for v in varianti:
                        v_id = str(v.get('id'))
                        info = mappa_info_varianti.get(v_id, {})
                        
                        ext = info.get('formato') or None
                        nome_f = f"{nome_base} {ext}".strip()
                        
                        img_v = info.get('img') or def_img
                        url_img = f"{base_url}/images/products/{p_id}/{img_v}" if img_v else None
                        
                        prezzo_v = prezzo_padre + float(v.get('price', 0))
                        prezzo_f = self.calcola_prezzo_finale(p_id, v_id, prezzo_v, mappa_sconti)
                        
                        lista_pulita.append({'ID': f"{p_id}-{v_id}", 'Nome': nome_f, 'EAN': str(v.get('ean13', '')), 'Prezzo': f"{prezzo_f:.2f} €", 'Riferimento': v.get('reference', ''), 'Immagine': url_img, 'URL': f"{os.getenv('SITO_WEB_URL')}/index.php?id_product={p_id}&id_product_attribute={v_id}&controller=product"})

            self.listino_df = pd.DataFrame(lista_pulita)
            self.listino_df.to_csv("data/listino_cache.csv", index=False, sep=";")
            self.after(0, lambda: self.status_label.configure(text=f"Sincronizzati {len(lista_pulita)} articoli", text_color="green"))

        except Exception as e:
            print(f"Errore: {e}")
            self.after(0, lambda: self.status_label.configure(text="Errore sincronizzazione (Vedi console)", text_color="red"))

    def calcola_prezzo_finale(self, p_id, v_id, prezzo_netto, mappa_sconti):
        s = mappa_sconti.get(f"{p_id}-{v_id}") or mappa_sconti.get(f"{p_id}-0")
        
        if s:
            ridu = float(s.get('reduction', 0))
            if s.get('reduction_type') == 'amount':
                prezzo_netto -= ridu
            else:
                prezzo_netto -= (prezzo_netto * ridu)
        
        return round(prezzo_netto * 1.22, 2)

    def carica_listino_cache(self):
        path = "data/listino_cache.csv"
        try:
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return pd.read_csv(path, sep=";")
        except Exception as e:
            print(f"Errore lettura cache: {e}")
        return pd.DataFrame(columns=['ID', 'Nome','EAN', 'Prezzo', 'Riferimento', 'Immagine', 'URL'])

    def pulisci_interfaccia(self):
        for widget in self.container_nostro.winfo_children():
            widget.destroy()

        for widget in self.scroll_risultati.winfo_children():
            widget.destroy()

    def avvia_ricerca_interna(self):
        query = self.entry_nome.get().strip()
        if not query: return
        
        self.pulisci_interfaccia()
        
        if self.listino_df is None: return

        query = query.lower()

        mask = (
            self.listino_df['Nome'].str.lower().str.contains(query, na=False) | 
            self.listino_df['Riferimento'].str.lower().str.contains(query, na=False)
        )
        risultati = self.listino_df[mask]

        if risultati.empty:
            self.status_label.configure(text="Nessun prodotto trovato nel listino interno.", text_color="orange")
            return
        
        if len(risultati) == 1:
            self.conferma_prodotto_interno(risultati.iloc[0])
        else:
            self.mostra_scelta_interna(risultati)

    def esegui_ricerca(self, event=None):
        if self.var_usa_listino.get():
            self.avvia_ricerca_interna()
        else:
            self.avvia_ricerca_web()

    def mostra_scelta_interna(self, df_risultati):
        scroll = ctk.CTkScrollableFrame(self.container_nostro, label_text="Trovati più prodotti. Seleziona:")
        scroll.pack(fill="both", expand=True)
        
        for index, row in df_risultati.iterrows():
            btn = ctk.CTkButton(scroll, text=f"{row['Nome']} ({row['Riferimento']})", 
                                anchor="w", fg_color="#333", height=40,
                                command=lambda p=row: self.conferma_prodotto_interno(p))
            btn.pack(fill="x", pady=2)

    def conferma_prodotto_interno(self, prodotto):
        self.btn_cerca.configure(state="disabled")
        nome_search = ""
        
        for sito in ["amazon", "notino", "pinalli", "douglas", "hairgallery", "capellopoint", "sephora", "marionnaud", "ditano", "echarme", "ethos", "naima"]:
            path_file = os.path.join("temp", f"ricerca_{sito}.json")
            if os.path.exists(path_file):
                try: os.remove(path_file)
                except: pass

        if self.var_usa_listino.get() and isinstance(prodotto, (dict, pd.Series)):
            if isinstance(prodotto, pd.Series):
                prodotto = prodotto.to_dict()
            self.prodotto_nostro_selezionato = prodotto
            self.mappe_attuali = self.recupera_mappature_salvate(prodotto.get('Riferimento', ''))
            self.pulisci_interfaccia()
            self.aggiorna_grafico()
            self.mostra_card_nostra(prodotto)
            nome_search = prodotto['Nome']
        else:
            nome_search = prodotto if isinstance(prodotto, str) else prodotto.get('Nome', '')
            self.prodotto_nostro_selezionato = None
            self.mappe_attuali = {}
            self.pulisci_interfaccia()
            
        siti_selezionati = []
        mapping_siti = [
            (self.vars_siti["Amazon"], self.processo_amazon),
            (self.vars_siti["Notino"], self.processo_notino),
            (self.vars_siti["Pinalli"], self.processo_pinalli),
            (self.vars_siti["Douglas"], self.processo_douglas),
            (self.vars_siti["Hairgallery"], self.processo_hairgallery),
            (self.vars_siti["Capellopoint"], self.processo_capellopoint),
            (self.vars_siti["Sephora"], self.processo_sephora),
            (self.vars_siti["Marionnaud"], self.processo_marionnaud),
            (self.vars_siti["Ditano"], self.processo_ditano),
            (self.vars_siti["Echarme"], self.processo_echarme),
            (self.vars_siti["Ethos"], self.processo_ethos),
            (self.vars_siti["Naima"], self.processo_naima)
        ]

        for var, metodo in mapping_siti:
            if var.get():
                siti_selezionati.append(metodo)

        self.thread_attivi = len(siti_selezionati)

        if self.thread_attivi==0:
            self.status_label.configure(text="Nessun sito selezionato per la ricerca...", text_color="yellow")
            self.btn_cerca.configure(state="normal")
            return

        self.status_label.configure(text=f"Analisi avviata per: {nome_search}...", text_color="cyan")
        
        for metodo_processo in siti_selezionati:
            threading.Thread(target=metodo_processo, args=(nome_search,), daemon=True).start()

    def mostra_card_nostra(self, prodotto):
        for widget in self.container_nostro.winfo_children(): 
            widget.destroy()
        card = ctk.CTkFrame(self.container_nostro, fg_color="transparent")
        card.pack(pady=10, fill="x")

        lbl_img = ctk.CTkLabel(card, text="Caricamento...", width=150, height=100)
        lbl_img.pack(pady=5)

        if 'Immagine' in prodotto and str(prodotto['Immagine']).startswith("http"):
            self.carica_immagine_async(prodotto['Immagine'], lbl_img, size=(150, 100))
        
        ctk.CTkLabel(card, text=f"{prodotto['Nome']}", font=("Arial", 16, "bold"), wraplength=350, justify="left").pack(anchor="w", pady=0)
        ctk.CTkLabel(card, text=f"{prodotto['Prezzo']}", font=("Arial", 18, "bold"), text_color="#3498db").pack(anchor="w", pady=5)
        ctk.CTkLabel(card, text=f"Rif: {prodotto['Riferimento']}", text_color="gray").pack(anchor="w")
        
        if 'URL' in prodotto and str(prodotto['URL']) != "nan":
            ctk.CTkButton(self.container_nostro, text="Link Sito", fg_color="#555", command=lambda: webbrowser.open(prodotto['URL'])).pack(pady=0)

    def processo_amazon(self, query):
        esito = scarica_e_salva_amazon(query)
        
        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_amazon(query)
            else:
                self.status_label.configure(text=f"Amazon non disponibile", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_notino(self, query):
        esito = scarica_e_salva_notino(query)
        
        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_notino(query)
            else:
                self.status_label.configure(text=f"Errore Notino: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_pinalli(self, query):
        esito = scarica_e_salva_pinalli(query)
        
        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_pinalli(query)
            else:
                self.status_label.configure(text=f"Errore Pinalli: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_douglas(self, query):
        esito = scarica_e_salva_douglas(query)
        
        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_douglas(query)
            else:
                self.status_label.configure(text=f"Errore Douglas: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_hairgallery(self, query):
        esito = scarica_e_salva_hairgallery(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_hairgallery(query)
            else:
                self.status_label.configure(text=f"Hairgallery: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_capellopoint(self, query):
        esito = scarica_e_salva_capellopoint(query)
        
        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_capellopoint(query)
            else:
                self.status_label.configure(text=f"Capellopoint: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_sephora(self, query):
        esito = scarica_e_salva_sephora(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_sephora(query)
            else:
                self.status_label.configure(text=f"Sephora: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_marionnaud(self, query):
        esito = scarica_e_salva_marionnaud(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_marionnaud(query)
            else:
                self.status_label.configure(text=f"Marionnaud: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_ditano(self, query):
        esito = scarica_e_salva_ditano(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_ditano(query)
            else:
                self.status_label.configure(text=f"Ditano: {esito}", text_color="red")
                self.decrementa_thread()

        if not self.is_closing and self.winfo_exists():
            self.after(0, finalizza)

    def processo_echarme(self, query):
        esito = scarica_e_salva_echarme(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_echarme(query)
            else:
                self.status_label.configure(text=f"E-charme: {esito}", text_color="red")
                self.decrementa_thread
        
        if not self.is_closing and self.winfo_exists:
            self.after(0, finalizza)

    def processo_ethos(self, query):
        esito = scarica_e_salva_ethos(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_ethos(query)
            else:
                self.status_label.configure(text=f"Ethos: {esito}", text_color="red")
                self.decrementa_thread
        
        if not self.is_closing or not self.winfo_exists:
            self.after(0, finalizza)

    def processo_naima(self, query):
        esito = scarica_e_salva_naima(query)

        def finalizza():
            if self.is_closing or not self.winfo_exists(): return
            if esito == "SUCCESS":
                self.analizza_risultati_naima(query)
            else:
                self.status_label.configure(text=f"Naima: {esito}", text_color="red")
                self.decrementa_thread
        
        if not self.is_closing or not self.winfo_exists:
            self.after(0, finalizza)

    def normalizza_per_match(self, testo):
        if not testo: return ""
        return re.sub(r'[^a-z0-9]', '', testo.lower())

    def clean_query(self, query):
        query = re.sub(r'\b\d+\s*(ml|gr|g|fl\.?\s*oz|oz)\b', '', query, flags=re.IGNORECASE)
        parole_inutili = ['vapo', 'vaporisateur', 'spray', 'natural', 'profumo', 'eau de toilette', 'edt', 'edp', 'eau de parfum', 'mascara', '-', 'extra', 'volume']
        for parola in parole_inutili:
            query = re.sub(rf'\b{parola}\b', '', query, flags=re.IGNORECASE)
        query = re.sub(r'[^\w\s]', ' ', query)
        query = " ".join(query.split())
        return query.strip()

    def analizza_risultati_amazon(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_amazon.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_amazon(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Amazon: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            def normalizza(t):
                t = t.lower()
                t = re.sub(r'[^a-z0-9 ]', ' ', t)
                parole = [w for w in t.split()]
                return " ".join(parole)

            query_clean = normalizza(query)

            risultati_finali = []
            for item in dati:
                score = fuzz.token_set_ratio(query_clean, item['Nome_Amazon'])

                if score >= 70:
                    item['match_score'] = score
                    risultati_finali.append(item)

            risultati_finali = sorted(risultati_finali, key=lambda x: x['match_score'], reverse=True)

            self.after(0, lambda: self.mostra_lista_amazon(risultati_finali))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore critico Amazon: {e}")
            self.decrementa_thread()

    def analizza_risultati_notino(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_notino.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_notino(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Notino: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            # Matching Fuzzy
            nomi_notino = [p['Nome'] for p in dati]
            risultati = process.extract(query, nomi_notino, scorer=fuzz.token_set_ratio, limit=len(nomi_notino))
            
            risultati_finali = []
            for nome, score in risultati:
                if score >= 70:
                    item = next(p for p in dati if p['Nome'] == nome)
                    item['match_score'] = score
                    risultati_finali.append(item)

            self.after(0, lambda: self.mostra_lista_notino(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Notino: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Notino: {e}")
            self.decrementa_thread()

    def analizza_risultati_pinalli(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_pinalli.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_pinalli(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Pinalli: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            risultati_finali = []
            
            for item in dati:
                nome_prodotto = item.get('Nome', '')
                score = fuzz.token_set_ratio(query, nome_prodotto)
                
                if score >= 80:
                    nuovo_item = item.copy()
                    nuovo_item['match_score'] = score
                    risultati_finali.append(nuovo_item)

            self.after(0, lambda: self.mostra_lista_pinalli(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Pinalli: Analisi completata", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Pinalli: {e}")
            self.decrementa_thread()

    def analizza_risultati_douglas(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_douglas.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_douglas(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Douglas: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            # Matching Fuzzy
            nomi_douglas = [p['Nome'] for p in dati]
            risultati = process.extract(query, nomi_douglas, scorer=fuzz.token_set_ratio, limit=len(nomi_douglas))
            
            risultati_finali = []
            for nome, score in risultati:
                if score >= 70:
                    item = next(p for p in dati if p['Nome'] == nome)
                    item['match_score'] = score
                    risultati_finali.append(item)

            self.after(0, lambda: self.mostra_lista_douglas(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Douglas: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Douglas: {e}")
            self.decrementa_thread()

    def analizza_risultati_hairgallery(self, query):
        path_json = os.path.join("temp", "ricerca_hairgallery.json")
        
        if not os.path.exists(path_json):
            self.status_label.configure(text="Hairgallery: Nessun dato", text_color="orange")
            self.decrementa_thread()
            return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)
            
            nomi_hairgallery = [p['Nome'] for p in dati]
            risultati = process.extract(query, nomi_hairgallery, scorer=fuzz.token_set_ratio, limit=len(nomi_hairgallery))
            
            risultati_finali = []
            for nome, score in risultati:
                if score >= 60:
                    item = next(p for p in dati if p['Nome'] == nome)
                    item['match_score'] = score
                    risultati_finali.append(item)
            
            self.after(0, lambda: self.mostra_lista_hairgallery(risultati_finali))
            
        except Exception as e:
            print(f"Errore analisi Hairgallery: {e}")
        finally:
            self.decrementa_thread()

    def analizza_risultati_capellopoint(self, query):
        path_json = os.path.join("temp", "ricerca_capellopoint.json")
        
        if not os.path.exists(path_json):
            self.decrementa_thread()
            return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)
            
            nomi_capellopoint = [p['Nome'] for p in dati]

            # Matching fuzzy
            risultati = process.extract(query, nomi_capellopoint, scorer=fuzz.token_set_ratio, limit=len(nomi_capellopoint))
            
            risultati_finali = []
            for nome, score in risultati:
                if score >= 70:
                    item = next(p for p in dati if p['Nome'] == nome)
                    item['match_score'] = score
                    risultati_finali.append(item)
            
            self.after(0, lambda: self.mostra_lista_capellopoint(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Capellopoint: Completato", text_color="green"))
            
        except Exception as e:
            print(f"Errore analisi Capellopoint: {e}")
        finally:
            self.decrementa_thread()

    def analizza_risultati_sephora(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_sephora.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_sephora(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Sephora: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            # Matching Fuzzy
            nomi_sephora = [p['Nome'] for p in dati]
            risultati = process.extract(query, nomi_sephora, scorer=fuzz.token_set_ratio, limit=len(nomi_sephora))
            
            risultati_finali = []
            for nome, score in risultati:
                if score >= 70:
                    item = next(p for p in dati if p['Nome'] == nome)
                    item['match_score'] = score
                    risultati_finali.append(item)

            self.after(0, lambda: self.mostra_lista_sephora(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Sephora: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Sephora: {e}")
            self.decrementa_thread()

    def analizza_risultati_marionnaud(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_marionnaud.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_marionnaud(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Marionnaud: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            # Matching Fuzzy
            nomi_marionnaud = [p['Nome'] for p in dati]
            risultati = process.extract(query, nomi_marionnaud, scorer=fuzz.token_set_ratio, limit=len(nomi_marionnaud))
            
            risultati_finali = []
            for nome, score in risultati:
                if score >= 60:
                    item = next(p for p in dati if p['Nome'] == nome)
                    item['match_score'] = score
                    risultati_finali.append(item)

            self.after(0, lambda: self.mostra_lista_marionnaud(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Marionnaud: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Marionnaud: {e}")
            self.decrementa_thread()

    def analizza_risultati_ditano(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_ditano.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_ditano(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Ditano: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            if not dati:
                self.status_label.configure(text="Ditano:Nessun risultato", text_color="orange")
                self.decrementa_thread()
                return
            
            query = self.clean_query(query)
            query_gestionale = self.normalizza_per_match(query)
            risultati_finali = []

            for item in dati:
                n_norm = self.normalizza_per_match(item['Nome'])

                score = fuzz.partial_ratio(query_gestionale, n_norm)
                if score >= 70: 
                    item['MatchScore'] = score
                    risultati_finali.append(item)

            risultati_finali.sort(key=lambda x: x['MatchScore'], reverse=True)
            self.after(0, lambda: self.mostra_lista_ditano(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Ditano: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Ditano: {e}")
            self.decrementa_thread()

    def analizza_risultati_echarme(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_echarme.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_echarme(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Echarme: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            if not dati:
                self.status_label.configure(text="Echarme: Nessun risultato", text_color="orange")
                self.decrementa_thread()
                return
            
            query = self.clean_query(query)
            query_gestionale = self.normalizza_per_match(query)
            risultati_finali = []

            for item in dati:
                n_norm = self.normalizza_per_match(item['Nome'])

                score = fuzz.partial_ratio(query_gestionale, n_norm)
                if score >= 70: 
                    item['MatchScore'] = score
                    risultati_finali.append(item)

            risultati_finali.sort(key=lambda x: x['MatchScore'], reverse=True)
            self.after(0, lambda: self.mostra_lista_echarme(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Echarme: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Echarme: {e}")
            self.decrementa_thread()

    def analizza_risultati_ethos(self, query, tentativo=0):
        path_json = os.path.join("temp", "ricerca_ethos.json")

        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_ethos(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Ethos: Timeout", text_color="red")
                self.decrementa_thread()
                return

        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)

            if not dati:
                self.status_label.configure(text="Ethos: Nessun risultato", text_color="orange")
                self.decrementa_thread()
                return
            
            query = self.clean_query(query)
            query_gestionale = self.normalizza_per_match(query)
            risultati_finali = []

            for item in dati:
                n_norm = self.normalizza_per_match(item['Nome'])

                score = fuzz.partial_ratio(query_gestionale, n_norm)
                if score >= 70: 
                    item['MatchScore'] = score
                    risultati_finali.append(item)

            risultati_finali.sort(key=lambda x: x['MatchScore'], reverse=True)
            self.after(0, lambda: self.mostra_lista_ethos(risultati_finali))
            self.after(0, lambda: self.status_label.configure(text="Ethos: Completato", text_color="green"))
            self.decrementa_thread()

        except Exception as e:
            print(f"Errore Ethos: {e}")
            self.decrementa_thread()

    def analizza_risultati_naima(self, query, tentativo=0):
        path_json = os.path.join('temp', 'ricerca_naima.json')
        if not os.path.exists(path_json):
            if tentativo < 10:
                self.after(2000, lambda: self.analizza_risultati_naima(query, tentativo+1))
                return
            else:
                self.status_label.configure(text="Naima: Timeout", text_color="red")
                self.decrementa_thread()
                return
        try:
            with open(path_json, "r", encoding="utf-8") as f:
                dati = json.load(f)
            if not dati:
                self.status_label.configure(text="Naima: Nessun risultato", text_color="orange")
                self.decrementa_thread()
                return
            query = self.clean_query(query)
            query_gestionale = self.normalizza_per_match(query)
            risultati_finali = []
            for item in dati:
                n_norm = self.normalizza_per_match(item['Nome'])
                score = fuzz.partial_ratio(query_gestionale, n_norm)
                if score >= 85:
                    item['MatchScore'] = score
                    risultati_finali.append(item)
            risultati_finali.sort(key=lambda x: x['MatchScore'], reverse=True)
            self.after(0, self.mostra_lista_naima(risultati_finali))
            self.after(0, self.status_label.configure(text="Naima: Completato", text_color="green"))
            self.decrementa_thread
        except Exception as e:
            print(f"Errore Naima: {e}")
            self.decrementa_thread()

    def mostra_lista_amazon(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("amazon", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ASIN')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_amazon(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_notino(self, lista_prodotti):
        def renderizza():    
            id_salvati = self.mappe_attuali.get("notino", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_notino(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_pinalli(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("pinalli", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_pinalli(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_douglas(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("douglas", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_douglas(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_hairgallery(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("hairgallery", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_hairgallery(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_capellopoint(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("capellopoint", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_capellopoint(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_sephora(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("sephora", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_sephora(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_marionnaud(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("marionnaud", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_marionnaud(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_ditano(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("ditano", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_ditano(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_echarme(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("echarme", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse = True)
            for prod in lista_ordinata:
                self.crea_mini_card_echarme(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_ethos(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("ethos", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            lista_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse=True)
            for prod in lista_ordinata:
                self.crea_mini_card_ethos(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def mostra_lista_naima(self, lista_prodotti):
        def renderizza():
            id_salvati = self.mappe_attuali.get("naima", [])
            if not isinstance(id_salvati, list): id_salvati = [id_salvati]
            id_salvati_str = [str(i) for i in id_salvati]
            list_ordinata = sorted(lista_prodotti, key=lambda p: str(p.get('ID')) in id_salvati_str, reverse=True)
            for prod in list_ordinata:
                self.crea_mini_card_naima(self.scroll_risultati, prod)
            self.aggiorna_grafico()
        if not self.is_closing and self.winfo_exists():
            self.after(0, renderizza)

    def carica_immagine_async(self, url, label_widget, size=(80, 80)):
        
        if not url: 
            return

        def _loader():
            try:
                mio_sito_url = "profumeriecalcagni.com" 
                api_key = os.getenv("API_KEY_SITO")
                if mio_sito_url in url and "/api/" in url:
                    response = requests.get(url, auth=(api_key, ''), timeout=10)
                else:
                    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                    response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    img_data = Image.open(BytesIO(response.content))
                    
                    if img_data.mode in ("RGBA", "P"):
                        img_data = img_data.convert("RGB")
                    
                    img_ctk = ctk.CTkImage(light_image=img_data, size=size)
                    
                    if not self.is_closing and self.winfo_exists():
                        self.after(0, lambda: label_widget.configure(image=img_ctk, text=""))
                        label_widget.image = img_ctk 
                else:
                    print(f"Errore download immagine: Status {response.status_code} per {url}")
                    
            except Exception as e:
                print(f"Errore critico caricamento immagine: {e}")

        threading.Thread(target=_loader, daemon=True).start()

    def crea_mini_card_amazon(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("amazon", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ASIN')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)        
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))
        
        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ASIN'], "amazon", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ASIN'], "amazon", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)
        
        ctk.CTkLabel(card, text=f"{prod['Nome_Amazon']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))
        prezzo_amz = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_amz} €", font=("Arial", 20, "bold"), 
                     text_color="#F39C12").grid(row=1, column=1, sticky="w", padx=5)
        self.aggiungi_label_differenza(card, prezzo_amz)
        ctk.CTkButton(card, text="Vedi su Amazon ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_notino(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("notino", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"
        
        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "notino", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "notino", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_notino = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_notino} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_notino)

        ctk.CTkButton(card, text="Vedi su Notino ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_pinalli(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("pinalli", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))
        
        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "pinalli", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "pinalli", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)


        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_pinalli = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_pinalli} €", font=("Arial", 20, "bold"), 
                     text_color="#27ae60").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_pinalli)

        ctk.CTkButton(card, text="Vedi su Pinalli ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_douglas(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("douglas", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "douglas", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "douglas", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_douglas = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_douglas} €", font=("Arial", 20, "bold"), 
                     text_color="#d35400").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_douglas)

        ctk.CTkButton(card, text="Vedi su Douglas ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_hairgallery(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("hairgallery", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "hairgallery", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "hairgallery", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)


        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_hairgallery = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_hairgallery} €", font=("Arial", 20, "bold"), 
                     text_color="#e67e22").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_hairgallery)

        ctk.CTkButton(card, text="Vedi su Hairgallery ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_capellopoint(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("capellopoint", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "capellopoint", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "capellopoint", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)


        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_capellopoint = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_capellopoint} €", font=("Arial", 20, "bold"), 
                     text_color="#16a085").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_capellopoint)

        ctk.CTkButton(card, text="Vedi su Capellopoint ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_sephora(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("sephora", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"
        
        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "sephora", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "sephora", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_sephora = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_sephora} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_sephora)

        ctk.CTkButton(card, text="Vedi su Sephora ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_marionnaud(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("marionnaud", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)

        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"
        
        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "marionnaud", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "marionnaud", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_marionnaud = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_marionnaud} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_marionnaud)

        ctk.CTkButton(card, text="Vedi su Marionnaud ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_ditano(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("ditano", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)
        if 'Immagine' in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))

        colore_score = "#00FF00"
        
        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "ditano", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "ditano", btn_action))
    
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"), 
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))

        prezzo_ditano = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_ditano} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)

        self.aggiungi_label_differenza(card, prezzo_ditano)

        ctk.CTkButton(card, text="Vedi su Ditano ↗", height=25, width=100, fg_color="#444",
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)
        
    def crea_mini_card_echarme(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("echarme", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)
        if "Immagine" in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))
        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "echarme", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "echarme", btn_action))
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"),
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))
        
        prezzo_echarme = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_echarme} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)
        
        self.aggiungi_label_differenza(card, prezzo_echarme)

        ctk.CTkButton(card, text="Vedi su E-charme ↗", height=25, width=100, fg_color="#444", 
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_ethos(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("ethos", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)
        if "Immagine" in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))
        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "ethos", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "ethos", btn_action))
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"),
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))
        
        prezzo_ethos = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_ethos} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)
        
        self.aggiungi_label_differenza(card, prezzo_ethos)

        ctk.CTkButton(card, text="Vedi su Ethos ↗", height=25, width=100, fg_color="#444", 
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def crea_mini_card_naima(self, genitore, prod):
        id_salvati = self.mappe_attuali.get("naima", [])
        if not isinstance(id_salvati, list): id_salvati = [id_salvati]
        is_associato = str(prod.get('ID')) in [str(i) for i in id_salvati]

        colore_bordo = "#f1c40f" if is_associato else "gray"
        spessore_bordo = 3 if is_associato else 1
        card = ctk.CTkFrame(genitore, fg_color=("#E0E0E0", "#333"), border_width=spessore_bordo, border_color=colore_bordo)
        card.pack(fill="x", pady=5, padx=2)
        card.grid_columnconfigure(0, weight=0)
        card.grid_columnconfigure(1, weight=1)

        lbl_img = ctk.CTkLabel(card, text="NO IMAGE", width=80, height=80, fg_color="#555")
        lbl_img.grid(row=0, column=0, rowspan=3, padx=5, pady=5)
        if "Immagine" in prod:
            self.carica_immagine_async(prod['Immagine'], lbl_img, size=(80,80))
        colore_score = "#00FF00"

        if is_associato:
            btn_action = ctk.CTkButton(card, text="Rimuovi prodotto", height=25, width=120, fg_color="#c0392b", hover_color="#a93226")
            btn_action.configure(command=lambda: self.rimuovi_riferimento(prod['ID'], "naima", btn_action))
        else:
            btn_action = ctk.CTkButton(card, text="Salva prodotto", height=25, width=120, fg_color="#444")
            btn_action.configure(command=lambda: self.mappa_riferimento(prod['ID'], "naima", btn_action))
        btn_action.grid(row=1, column=1, sticky="e", padx=5, pady=5)

        ctk.CTkLabel(card, text=f"{prod['Nome']}", font=("Arial", 12, "bold"),
                     text_color=colore_score, wraplength=350, justify="left").grid(row=0, column=1, sticky="w", padx=5, pady=(5,0))
        
        prezzo_naima = str(prod['Prezzo']).replace(" €", "").strip()
        ctk.CTkLabel(card, text=f"{prezzo_naima} €", font=("Arial", 20, "bold"), 
                     text_color="#8e44ad").grid(row=1, column=1, sticky="w", padx=5)
        
        self.aggiungi_label_differenza(card, prezzo_naima)

        ctk.CTkButton(card, text="Vedi su Naima ↗", height=25, width=100, fg_color="#444", 
                      command=lambda: webbrowser.open(prod['URL'])).grid(row=2, column=1, sticky="e", padx=5, pady=5)

    def aggiungi_label_differenza(self, genitore, prezzo_str):
        if self.prodotto_nostro_selezionato is None:
            return
        try:
            p_nostro_str = str(self.prodotto_nostro_selezionato['Prezzo']).replace("€", "").strip()
            p_nostro = float(p_nostro_str)
            p_conc = float(prezzo_str.replace(",", "."))

            diff = p_nostro - p_conc
            
            if diff > 0:
                txt = f"Risparmio: {diff:.2f}€"
                col = "#e74c3c"
            elif diff < 0:
                txt = f"Noi siamo meno cari di {abs(diff):.2f}€"
                col = "#2ecc71"
            else:
                txt = "Stesso prezzo"
                col = "gray"
            
            ctk.CTkLabel(genitore, text=txt, font=("Arial", 12, "bold"), text_color=col).grid(row=2, column=1, sticky="w", padx=5)
        except: pass

    def mappa_riferimento(self, riferimento_concorrente, fonte, bottone_cliccato=None):
        try:
            if self.prodotto_nostro_selezionato is None:
                self.status_label.configure(text="Errore: Nessun prodotto interno selezionato.", text_color="red")
                return

            riferimento_nostro = str(self.prodotto_nostro_selezionato['Riferimento'])
            
            folder_path = "data"
            if not os.path.exists(folder_path):
                os.makedirs(folder_path)
            
            path_mappa = os.path.join(folder_path, "mappaDati.json")

            mappature = {}
            if os.path.exists(path_mappa):
                try:
                    with open(path_mappa, "r", encoding="utf-8") as f:
                        mappature = json.load(f)
                except json.JSONDecodeError:
                    mappature = {}
            
            if riferimento_nostro not in mappature:
                mappature[riferimento_nostro] = {}
            
            if fonte not in mappature[riferimento_nostro] or not isinstance(mappature[riferimento_nostro][fonte], list):
                vecchio_valore = mappature[riferimento_nostro].get(fonte)

                if isinstance(vecchio_valore, list):
                    nuova_lista = vecchio_valore
                elif vecchio_valore is not None:
                    nuova_lista = [vecchio_valore]
                else:
                    nuova_lista = []
                
                mappature[riferimento_nostro][fonte] = nuova_lista

            if riferimento_concorrente not in mappature[riferimento_nostro][fonte]:
                mappature[riferimento_nostro][fonte].append(riferimento_concorrente)

            temp_path = path_mappa + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(mappature, f, indent=4, ensure_ascii=False)
            os.replace(temp_path, path_mappa)

            self.status_label.configure(text=f"Mappatura salvata: {riferimento_nostro} -> {fonte}", text_color="green")
            if bottone_cliccato:
                bottone_cliccato.configure(state="disabled", text="Salvato")
            
            self.aggiorna_grafico()
        except Exception as e:
            print(f"Errore di salvataggio dettagliato: {e}") 
            self.status_label.configure(text=f"Errore salvataggio: {e}", text_color="red")

    def rimuovi_riferimento(self, riferimento_concorrente, fonte, bottone_cliccato=None):
        try:
            if self.prodotto_nostro_selezionato is None:
                return

            riferimento_nostro = str(self.prodotto_nostro_selezionato['Riferimento'])
            path_mappa = os.path.join("data", "mappaDati.json")

            if os.path.exists(path_mappa):
                with open(path_mappa, "r", encoding="utf-8") as f:
                    mappature = json.load(f)

                if riferimento_nostro in mappature and fonte in mappature[riferimento_nostro]:
                    lista_attuale = mappature[riferimento_nostro][fonte]

                    if not isinstance(lista_attuale, list):
                        lista_attuale = [lista_attuale] if lista_attuale else []

                    nuova_lista = [id_per_sito for id_per_sito in lista_attuale 
                                if str(id_per_sito) != str(riferimento_concorrente)]

                    mappature[riferimento_nostro][fonte] = nuova_lista

                    with open(path_mappa, "w", encoding="utf-8") as f:
                        json.dump(mappature, f, indent=4, ensure_ascii=False)

                    self.mappe_attuali[fonte] = nuova_lista

                    self.status_label.configure(text=f"Associazione rimossa da {fonte}", text_color="orange")
                    
                    if bottone_cliccato:
                        bottone_cliccato.configure(state="disabled", text="Rimosso", fg_color="gray")
            
            self.aggiorna_grafico()            
        except Exception as e:
            print(f"Errore rimozione: {e}")
            self.status_label.configure(text=f"Errore rimozione: {e}", text_color="red")

    def recupera_mappature_salvate(self, riferimento_nostro):
        path_mappa = os.path.join("data", "mappaDati.json")
        if os.path.exists(path_mappa):
            try:
                with open(path_mappa, "r", encoding="utf-8") as f:
                    tutte_mappature = json.load(f)
                    return tutte_mappature.get(str(riferimento_nostro), {})
            except:
                return {}
        return {}

    def aggiorna_grafico(self):

        if self.is_closing or not self.winfo_exists():
            return

        self.ax.clear()
        self.ax.set_facecolor('#2b2b2b')

        if self.prodotto_nostro_selezionato is None:
            self.ax.set_title("SELEZIONA UN PRODOTTO", color='white', fontsize=10)
            self.canvas.draw()
            return

        if self.prodotto_nostro_selezionato is None:
            self.canvas.draw()
            return

        try:
            p_interno = str(self.prodotto_nostro_selezionato.get('Prezzo', '0'))
            prezzo_nostro = float(p_interno.replace('€', '').replace(',', '.').strip())
        except:
            prezzo_nostro = 0

        nomi_barre = []
        prezzi_barre = []

        for fonte, id_salvati in self.mappe_attuali.items():
            if not id_salvati:
                continue
            
            path_tmp = os.path.join("temp", f"ricerca_{fonte}.json")
            
            if os.path.exists(path_tmp):
                try:
                    with open(path_tmp, "r", encoding="utf-8") as f:
                        prodotti_ricerca = json.load(f)
                    
                    lista_ids = id_salvati if isinstance(id_salvati, list) else [id_salvati]
                    lista_ids_str = [str(i) for i in lista_ids]
                    cont=0
                    for p in prodotti_ricerca:
                        p_id = str(p.get('ASIN') if fonte == 'amazon' else p.get('ID'))
                        cont+=1
                        if p_id in lista_ids_str:
                            try:
                                p_prezzo = float(str(p.get('Prezzo')).replace('€', '').replace(',', '.').strip())
                                label_univoca=(f"{fonte.capitalize()} {cont}")
                                nomi_barre.append(label_univoca)
                                prezzi_barre.append(p_prezzo)
                            except:
                                continue
                except Exception as e:
                    print(f"Errore lettura file temp {fonte}: {e}")

        if nomi_barre:
            bars = self.ax.bar(nomi_barre, prezzi_barre, color='#1f538d', width=0.5)
            self.ax.bar_label(bars, padding=3, color='white', fmt='%.2f €', fontsize=8)

        if prezzo_nostro > 0:
            self.ax.axhline(y=prezzo_nostro, color='#e74c3c', linestyle='--', linewidth=2)
            x_pos = -0.5 if nomi_barre else 0
            self.ax.text(x_pos, prezzo_nostro, f" {prezzo_nostro}€", color='#e74c3c', 
                        va='bottom', fontweight='bold', fontsize=9)

        self.ax.tick_params(axis='both', colors='white', labelsize=8)
        for spine in self.ax.spines.values():
            spine.set_visible(False)
        self.ax.yaxis.grid(True, linestyle='--', alpha=0.2)
        self.ax.set_title("CONFRONTO PREZZI SALVATI", color='white', fontsize=10, fontweight='bold')

        self.canvas.draw()

    def toggle_listino(self):
        self.focus()
        self.entry_nome.delete(0, 'end')
        if self.var_usa_listino.get():
            self.frame_nostro.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
            self.frame_dati.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
            self.frame_risultati.grid(row=0, column=1, rowspan=2, padx=10, pady=10, sticky="nsew")
            self.frame_visualizzazione.grid_columnconfigure(0, weight=1)
            self.status_label.configure(text="Modalità: Listino Interno + Web")
            self.entry_nome.configure(placeholder_text="Inserisci Nome Prodotto o SKU per ricerca interna...", height=40, width=400)
        else:
            self.frame_nostro.grid_forget()
            self.frame_dati.grid_forget()
            self.frame_risultati.grid(row=0, column=0, columnspan=2, rowspan=2, padx=10, pady=10, sticky="nsew")
            self.frame_visualizzazione.grid_columnconfigure(0, weight=0)
            self.status_label.configure(text="Modalità: Solo Ricerca Web")
            self.entry_nome.configure(placeholder_text="Cerca sul Web...", height=40, width=400)

    def avvia_ricerca_web(self):
        query = self.entry_nome.get().strip()
        if not query:
            self.status_label.configure(text="Inserisci un nome prodotto!", text_color="red")
            return
        self.conferma_prodotto_interno(query)

    def carica_impostazioni(self):
        dati = {}
        if os.path.exists(self.file_settings):
            with open(self.file_settings, "r") as f:
                dati = json.load(f)
        
        for sito in self.lista_nomi_siti:
            stato = dati.get(sito, True)
            self.vars_siti[sito] = ctk.BooleanVar(value=stato)
    
    def salva_impostazioni(self):
        dati = {sito: var.get() for sito, var in self.vars_siti.items()}
        with open(self.file_settings, "w") as f:
            json.dump(dati, f, indent=4)

    def open_menu(self):
        if hasattr(self, "menu_siti") and self.menu_siti.winfo_exists():
            self.menu_siti.destroy()
            return
        
        self.menu_siti = ctk.CTkToplevel(self)
        self.menu_siti.overrideredirect(True)

        x = self.btn_cerca.winfo_rootx()
        y = self.btn_tendina_filtri.winfo_rooty() + self.btn_tendina_filtri.winfo_height() + 6
        self.menu_siti.geometry(f"300x500+{x}+{y}")
        self.menu_siti.attributes("-topmost", True)

        frame_interno = ctk.CTkFrame(self.menu_siti, border_width=1)
        frame_interno.pack(fill="both", expand=True, padx=2, pady=2)

        ctk.CTkLabel(frame_interno, text="Siti inclusi:", font=("Roboto", 12, "bold")).pack(pady=5)

        for sito in self.lista_nomi_siti:
            cb = ctk.CTkCheckBox(
                frame_interno, text=sito,
                variable=self.vars_siti[sito],
                command=self.salva_impostazioni, 
                checkbox_width=18, checkbox_height=18, font=("Roboto", 11)
            )
            cb.pack(padx=10, pady=5, anchor="w")

        btn_chiudi = ctk.CTkButton(frame_interno, text="OK", height=20, fg_color="#106bf3", 
                                command=self.menu_siti.destroy)
        btn_chiudi.pack(pady=10, padx=10, fill="x")

        self.menu_siti.bind("<FocusOut>", lambda e: self.menu_siti.destroy())

    def decrementa_thread(self):
        self.thread_attivi -= 1
        if self.thread_attivi <= 0:
            self.thread_attivi = 0
            self.after(0, lambda: self.btn_cerca.configure(state="normal"))
            self.after(0, lambda: self.status_label.configure(text="Tutte le analisi completate.", text_color="green"))

    def on_closing(self):
        try:
            self.is_closing = True
            
            plt.close('all')
            
            self.quit()
            
            self.destroy()
            
            import os
            os._exit(0) 
        except:
            import os
            os._exit(0)

if __name__ == "__main__":
    app = AppConfronto()
    app.mainloop()