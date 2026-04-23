import os
from PIL import Image
import sys

def remove_small_images(directory, max_width=1, max_height=1):
    """
    Parcourt le dossier spécifié et supprime les images dont la taille est 
    inférieure ou égale à max_width x max_height pixels.
    """
    removed_count = 0
    error_count = 0
    
    if not os.path.exists(directory):
        print(f"Erreur : Le dossier '{directory}' n'existe pas.")
        return

    print(f"Analyse des images dans '{directory}'...")
    
    # Parcourir tous les fichiers du dossier
    for filename in os.listdir(directory):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp')):
            filepath = os.path.join(directory, filename)
            
            try:
                # Ouvrir l'image pour vérifier ses dimensions
                with Image.open(filepath) as img:
                    width, height = img.size
                    
                # Si l'image est fermée, on peut la supprimer (important sur Windows)
                if width <= max_width and height <= max_height:
                    os.remove(filepath)
                    print(f"🗑️ Supprimé : {filename} (Taille : {width}x{height} pixels)")
                    removed_count += 1
            except Exception as e:
                print(f"⚠️ Impossible de lire {filename} : {e}")
                error_count += 1

    print(f"\n--- Bilan du nettoyage ---")
    print(f"✅ Images supprimées : {removed_count}")
    if error_count > 0:
        print(f"❌ Erreurs rencontrées : {error_count}")

if __name__ == '__main__':
    # Définir le chemin vers le dossier cible 'images'
    current_dir = os.path.dirname(os.path.abspath(__file__))
    images_dir = os.path.join(current_dir, 'images')
    
    # Vérifier si Pillow (PIL) est installé
    try:
        import PIL
    except ImportError:
        print("La librairie 'Pillow' est requise. Installez-la avec : pip install Pillow")
        sys.exit(1)
        
    remove_small_images(images_dir, max_width=2, max_height=3)
