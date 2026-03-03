import os
import django

# Configuration de l'environnement Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gestion_documents.settings')
django.setup()

# Import des modèles après la configuration de Django
from demandes.models import TypeDocument

# Création des types de documents
def create_document_types():
    # Liste des diplômes à créer
    diplomes = [
        {
            'nom': 'Licence',
            'description': 'Diplôme de Licence (Bac+3)',
            'delai_traitement': 14
        },
        {
            'nom': 'Master',
            'description': 'Diplôme de Master (Bac+5)',
            'delai_traitement': 21
        },
        {
            'nom': 'Doctorat',
            'description': 'Diplôme de Doctorat (Bac+8)',
            'delai_traitement': 30
        },
        {
            'nom': 'Attestation de réussite',
            'description': 'Attestation provisoire de réussite à un diplôme',
            'delai_traitement': 7
        },
        {
            'nom': 'Relevé de notes',
            'description': 'Relevé détaillé des notes obtenues',
            'delai_traitement': 5
        }
    ]
    
    # Création des types de documents s'ils n'existent pas déjà
    for diplome in diplomes:
        TypeDocument.objects.get_or_create(
            nom=diplome['nom'],
            defaults={
                'description': diplome['description'],
                'delai_traitement': diplome['delai_traitement']
            }
        )
        print(f"Type de document '{diplome['nom']}' créé ou déjà existant.")

if __name__ == '__main__':
    print("Création des types de documents...")
    create_document_types()
    print("Terminé !")
