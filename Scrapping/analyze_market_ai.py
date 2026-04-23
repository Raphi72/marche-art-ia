import json
import os
import re
import random
from datetime import datetime

# --- Configuration ---
DATA_FILE = "art_market_data_v2.json"
OUTPUT_FILE = "art_market_data_v2.json" # Overwrite with enriched data

def parse_price(price_str):
    """
    Extracts a numeric value from a price string (e.g. "USD 4,500" -> 4500).
    Returns (currency, amount).
    """
    if not price_str:
        return None, 0
    
    # Remove standard garbage
    clean = price_str.upper().replace(",", "").replace(".", "")
    
    # Extract numbers
    numbers = re.findall(r'\d+', clean)
    if not numbers:
        return None, 0
    
    amount = int(numbers[0])
    
    # Extract currency
    currency = "USD" # Default
    if "EUR" in clean or "€" in clean: currency = "EUR"
    elif "GBP" in clean or "£" in clean: currency = "GBP"
    elif "HKD" in clean: currency = "HKD"
    
    return currency, amount

def generate_ai_analysis(item, api_key=None):
    """
    generates an analysis. 
    If api_key is provided, could call GPT/Gemini.
    Otherwise, uses logic-based 'Expert Simulation'.
    """
    
    # Extract numerical data
    cur_est, val_est = parse_price(item.get('price_estimate', ''))
    cur_real, val_real = parse_price(item.get('price_realized', ''))
    
    analysis = {
        "trend": "Neutre",
        "performance_score": 50, # 0-100
        "comment": "Données insuffisantes pour l'analyse.",
        "is_ai_generated": False
    }

    # Logic-based Analysis (Reliable & Free)
    if val_real > 0 and val_est > 0:
        ratio = val_real / val_est
        
        if ratio > 2.0:
            analysis["trend"] = "Explosion"
            analysis["performance_score"] = 95
            analysis["comment"] = f"Résultat exceptionnel ! L'œuvre a été vendue {ratio:.1f}x son estimation basse. Forte demande pour cet artiste."
        elif ratio > 1.2:
            analysis["trend"] = "Hausse"
            analysis["performance_score"] = 75
            analysis["comment"] = "Bonne performance, au-dessus des attentes du marché."
        elif ratio < 0.8:
            analysis["trend"] = "Baisse"
            analysis["performance_score"] = 30
            analysis["comment"] = "Résultat décevant, sous l'estimation basse. Le marché semble frileux."
        else:
            analysis["trend"] = "Dans l'estimation"
            analysis["performance_score"] = 50
            analysis["comment"] = "Conforme aux attentes des experts."
            
    elif val_real > 0:
         analysis["comment"] = "Vendu sans estimation publique préalable."
    
    # --- PLACEHOLDER FOR REAL GEN-AI API ---
    if api_key:
        try:
            # Here you would call openai.ChatCompletion.create(...)
            # Prompt: "Analyze this art sale: {item['artist']} - {item['title']} sold for {item['price_realized']}..."
            # For now, we utilize the logic-based approach as it's instant and requires no credits.
            pass 
        except Exception as e:
            print(f"API Error: {e}")

    return analysis

def main():
    if not os.path.exists(DATA_FILE):
        print(f"Fichier {DATA_FILE} introuvable. Lancez le scraper d'abord.")
        return

    print(f"Chargement des données depuis {DATA_FILE}...")
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Analyse de {len(data)} œuvres...")
    
    # Ask for key (optional)
    # api_key = input("Entrez votre clé API OpenAI/Gemini (ou Entrée pour mode Simulation) : ").strip()
    api_key = "" # Default to simulation for speed

    processed = 0
    for item in data:
        # Generate analysis
        analysis = generate_ai_analysis(item, api_key)
        
        # Inject into item
        item['ai_analysis'] = analysis
        processed += 1

    # Save
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"[SUCCÈS] {processed} œuvres analysées et enrichies.")
    print("Mettez à jour votre Dashboard pour voir les résultats !")

if __name__ == "__main__":
    main()
