# Intelligence décisionnelle par IA pour les segments du marché de l'art contemporain

Projet de clinique — Aivancity, 2025-2026

## Auteurs

- Jason Marolany
- Kylian Yeponde
- Louis Dartnell
- Raphaël Salé

## Commanditaires

Nicolas & Jean-François — Marchands d'art

## Problématique

> La valeur d'une œuvre d'art contemporain est-elle déterminée par ses qualités esthétiques intrinsèques, ou par les signaux sociaux qui entourent l'artiste et le marché ?

Ce projet reproduit et étend l'étude de référence :

> Lee, K., Park, J., Goree, S., Crandall, D., & Ahn, Y.-Y. (2024). *Social signals predict contemporary art prices better than visual features.* Scientific Reports, 14, 11615.

## Résultats clés

| Scénario | Lee et al. (2024) | Notre reproduction |
|---|---|---|
| Social metadata only (sans estimations) | R² = 0.73 | R² = 0.78 |
| Social + estimations professionnelles | R² = 0.92 | R² = 0.925 |
| Corrélation Google Trends ↔ prix | — | r = 0.01 |

**Conclusion :** Les signaux sociaux (historique de prix, prestige institutionnel, géographie) expliquent ~78 % de la variance des prix sans aucune information visuelle ni estimation professionnelle. La popularité grand public (Google Trends) n'a aucun impact sur les prix.

## Structure du projet

```
├── repro_split_temporel.ipynb    # Reproduction fidèle (split temporel) + scénario sans estimations
├── repro_split_80_20.ipynb       # Variante avec split aléatoire
├── old_vs_new.ipynb              # Analyse Old Market vs New Market
├── popularité.ipynb              # Analyse Google Trends vs prix de vente
├── feature_extractor.py          # Pipeline d'extraction de features visuelles (VGG16)
├── Data/
│   ├── df_for_ml_improved_up_to_2012.csv   # Dataset principal (34 200 transactions)
│   ├── transactions.csv                     # Transactions complètes (114 283)
│   ├── artist_popularity_results.csv        # Scores Google Trends par artiste
│   ├── df_for_ml_improved_old_market.csv    # Sous-ensemble marchés établis
│   ├── df_for_ml_improved_new_market.csv    # Sous-ensemble marchés émergents
│   └── Scrapping/                           # Données collectées par scraping
└── Scrapping/
    ├── art_market_scraper.py                # Scraper v1 (Christie's / Sotheby's)
    ├── art_market_scraper_v2.py             # Scraper v2
    ├── scrapping-IA.py                      # Scraping assisté par IA
    ├── clean_images.py                      # Nettoyage des images collectées
    └── site_donnee/                         # Prototype d'interface "bourse de l'art"
```

> **Note :** Le fichier `Data/Df_mloutfull.csv` (330 Mo) dépasse la limite de 100 Mo imposée par GitHub et n'est donc pas inclus dans ce dépôt. Il s'agit du dataset brut complet avant feature engineering. Tous les notebooks fonctionnent sans ce fichier car ils utilisent les datasets déjà préparés (`df_for_ml_improved_*.csv`).

## Technologies

- Python 3.13, Jupyter Notebook
- XGBoost, scikit-learn, pandas, NumPy
- Matplotlib, Seaborn
- TensorFlow / Keras (VGG16)
- Selenium, BeautifulSoup (scraping)

## Étude de référence

Lee, K., Park, J., Goree, S., Crandall, D., & Ahn, Y.-Y. (2024). Social signals predict contemporary art prices better than visual features. *Scientific Reports*, 14, 11615. [DOI: 10.1038/s41598-024-61237-6](https://doi.org/10.1038/s41598-024-61237-6)

Dataset original : [Figshare](https://figshare.com/articles/dataset/Social_signals_predict_contemporary_art_prices/25535069)
