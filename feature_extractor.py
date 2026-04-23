"""
Script d'extraction de caractéristiques visuelles d'œuvres d'art.

Ce script reproduit la méthodologie du papier "Quantifying visual features of art"
en extrayant des caractéristiques de bas et haut niveau à partir d'un corpus d'images.

Auteur: Gemini AI Expert
Date: 24 Mars 2026

Utilisation en ligne de commande :
python feature_extractor.py --images_dir /chemin/vers/images --csv_path /chemin/vers/transactions.csv
"""
import os
import argparse
import pandas as pd
import numpy as np
import cv2
from skimage.measure import shannon_entropy
from tqdm import tqdm

# Importations TensorFlow pour VGG16
# Mettre le niveau de log à ERROR pour éviter les messages d'information de TensorFlow
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
import tensorflow as tf
from tensorflow.keras.applications.vgg16 import VGG16, preprocess_input
from tensorflow.keras.models import Model

def get_high_level_model():
    """
    Charge le modèle VGG16 pré-entraîné sur ImageNet et le reconfigure pour
    extraire les caractéristiques de l'avant-dernière couche ('fc2').
    """
    print("Chargement du modèle VGG16 pré-entraîné...")
    # Charger le modèle VGG16 avec ses poids 'imagenet' et inclure les couches denses (fully-connected)
    base_model = VGG16(weights='imagenet', include_top=True)
    
    # Créer un nouveau modèle qui prend la même entrée que VGG16 mais
    # sort les activations de la couche 'fc2' (le vecteur de 4096 caractéristiques)
    feature_model = Model(inputs=base_model.input, outputs=base_model.get_layer('fc2').output)
    print("Modèle chargé.")
    return feature_model

def extract_low_level_features(image_bgr):
    """
    Calcule les caractéristiques visuelles de bas niveau pour une image donnée.
    
    Args:
        image_bgr (np.ndarray): Image chargée avec OpenCV (format BGR).

    Returns:
        dict: Un dictionnaire contenant les caractéristiques calculées.
    """
    features = {}

    # 1. Conversion des espaces de couleur
    image_gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    image_hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)

    # 2. Caractéristiques de Luminosité et Contraste
    # La luminosité est la moyenne du canal V (Value)
    # Le contraste RMS est l'écart-type des niveaux de gris normalisés
    v_channel = image_hsv[:, :, 2]
    features['brightness'] = np.mean(v_channel) / 255.0  # Normalisé [0, 1]
    features['contrast'] = np.std(image_gray / 255.0)   # Normalisé [0, 1]

    # 3. Distribution des couleurs (H, S, V)
    # On calcule la moyenne et l'écart-type pour chaque canal
    h_channel, s_channel, _ = cv2.split(image_hsv)
    features['hue_mean'] = np.mean(h_channel)
    features['hue_std'] = np.std(h_channel)
    features['saturation_mean'] = np.mean(s_channel)
    features['saturation_std'] = np.std(s_channel)

    # 4. Complexité Visuelle (densité des bords)
    # Utilisation du détecteur de contours Canny
    # Les seuils sont empiriques et peuvent être ajustés
    edges = cv2.Canny(image_gray, threshold1=100, threshold2=200)
    features['edge_density'] = np.sum(edges > 0) / edges.size
    
    # 5. Complexité (Entropie)
    # L'entropie de Shannon sur l'image en niveaux de gris
    features['shannon_entropy'] = shannon_entropy(image_gray)

    return features

def process_images(images_dir, transactions_df):
    """
    Fonction principale qui orchestre le traitement des images.
    
    Args:
        images_dir (str): Chemin du dossier contenant les images.
        transactions_df (pd.DataFrame): DataFrame chargé depuis transactions.csv.

    Returns:
        tuple: Un tuple contenant le DataFrame enrichi, la liste des IDs pour le mapping,
               et la liste des vecteurs de haut niveau.
    """
    # Initialiser le modèle VGG16
    feature_model = get_high_level_model()

    # Listes pour stocker les résultats
    low_level_results = []
    high_level_features_list = []
    processed_image_ids = []

    # Utiliser tqdm pour la barre de progression
    for index, row in tqdm(transactions_df.iterrows(), total=transactions_df.shape[0], desc="Traitement des images"):
        try:
            # Reconstruire le nom de fichier de l'image
            # Assumant que l'index du CSV correspond à l'index dans le nom de fichier
            artist_name = str(row['artist']).replace(' ', '_')
            image_index = row.name # ou une colonne 'id' si elle existe
            
            # Tente de trouver le bon nom de fichier. Adapter si la logique est différente.
            # Ici on suppose que l'index de la ligne est l'ID de l'image.
            # IMPORTANT: La logique de nom de fichier doit être correcte.
            # Par exemple : `f"{artist_name}_{row['image_id']}.jpg"`
            # Pour cet exemple, on utilise l'index du dataframe, ce qui peut être incorrect.
            # L'utilisateur doit s'assurer que 'row.name' est bien l'identifiant unique.
            image_filename = f"{artist_name}_{index}.jpg"
            image_path = os.path.join(images_dir, image_filename)

            if not os.path.exists(image_path):
                # print(f"Avertissement : Fichier non trouvé, ignoré : {image_path}")
                continue

            # Charger l'image avec OpenCV
            image_bgr = cv2.imread(image_path)
            if image_bgr is None:
                # print(f"Avertissement : Impossible de lire l'image, ignorée : {image_path}")
                continue

            # ---- 1. Extraction des caractéristiques de bas niveau ----
            low_features = extract_low_level_features(image_bgr)
            image_id = f"{artist_name}_{index}" # Créer un ID unique
            low_features['Image_ID'] = image_id
            low_level_results.append(low_features)

            # ---- 2. Extraction des caractéristiques de haut niveau ----
            # Pré-traitement pour VGG16
            img_resized = cv2.resize(image_bgr, (224, 224))
            img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
            img_array = np.expand_dims(img_rgb, axis=0)
            img_preprocessed = preprocess_input(img_array)
            
            # Prédiction du vecteur de caractéristiques
            high_features = feature_model.predict(img_preprocessed, verbose=0)
            high_level_features_list.append(high_features.flatten())
            
            # Garder une trace de l'ID pour le mapping
            processed_image_ids.append(image_id)

        except Exception as e:
            print(f"Erreur lors du traitement de la ligne {index}: {e}")
            continue

    # Convertir les résultats en un DataFrame pandas
    low_level_df = pd.DataFrame(low_level_results)
    
    # Fusionner les nouvelles caractéristiques avec le DataFrame original
    # On s'assure que le DataFrame original a aussi un 'Image_ID' pour la fusion
    transactions_df['Image_ID'] = [f"{str(row['artist']).replace(' ', '_')}_{idx}" for idx, row in transactions_df.iterrows()]
    
    enriched_df = pd.merge(transactions_df, low_level_df, on='Image_ID', how='inner')

    return enriched_df, processed_image_ids, high_level_features_list


def main():
    """
    Point d'entrée du script.
    """
    parser = argparse.ArgumentParser(description="Script d'extraction de caractéristiques visuelles d'art.")
    parser.add_argument("--images_dir", type=str, required=True, help="Chemin du dossier contenant les images d'art.")
    parser.add_argument("--csv_path", type=str, required=True, help="Chemin du fichier transactions.csv.")
    parser.add_argument("--output_csv", type=str, default="transactions_features.csv", help="Nom du fichier CSV de sortie enrichi.")
    parser.add_argument("--output_npy", type=str, default="high_level_features.npy", help="Nom du fichier .npy pour les caractéristiques de haut niveau.")
    parser.add_argument("--output_map", type=str, default="feature_mapping.csv", help="Nom du fichier de mapping pour les features .npy.")
    
    args = parser.parse_args()

    # Vérifier si les chemins existent
    if not os.path.isdir(args.images_dir):
        print(f"Erreur : Le dossier d'images n'existe pas : {args.images_dir}")
        return
    if not os.path.isfile(args.csv_path):
        print(f"Erreur : Le fichier CSV n'existe pas : {args.csv_path}")
        return

    # Charger le fichier de transactions
    print("Chargement de transactions.csv...")
    transactions_df = pd.read_csv(args.csv_path)

    # Lancer le traitement
    enriched_df, processed_image_ids, high_level_features_list = process_images(args.images_dir, transactions_df)

    if not enriched_df.empty:
        # ---- Sauvegarde des résultats ----
        print(f"""
Traitement terminé. {len(enriched_df)} images analysées avec succès.""")

        # 1. Sauvegarder le CSV enrichi
        print(f"Sauvegarde du CSV enrichi dans : {args.output_csv}")
        enriched_df.to_csv(args.output_csv, index=False)

        # 2. Sauvegarder les caractéristiques de haut niveau
        if high_level_features_list:
            high_level_array = np.array(high_level_features_list)
            print(f"Sauvegarde des caractéristiques de haut niveau (shape: {high_level_array.shape}) dans : {args.output_npy}")
            np.save(args.output_npy, high_level_array)

            # 3. Sauvegarder le fichier de mapping
            mapping_df = pd.DataFrame({'Image_ID': processed_image_ids})
            print(f"Sauvegarde du fichier de mapping dans : {args.output_map}")
            mapping_df.to_csv(args.output_map, index=False)
            
        print("""
Terminé.""")
    else:
        print("""
Aucune image n'a pu être traitée. Vérifiez les chemins et les noms de fichiers.""")


if __name__ == "__main__":
    main()
