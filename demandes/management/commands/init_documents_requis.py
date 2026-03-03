from django.core.management.base import BaseCommand
from demandes.models import TypeDocument, TypeDiplome, DocumentRequis

class Command(BaseCommand):
    help = 'Initialise les documents requis pour chaque type de diplôme'

    def handle(self, *args, **kwargs):
        # Création des types de documents
        types_documents = [
            # Documents pour la Licence
            {'nom': 'Relevé de notes L1', 'description': 'Relevé de notes de la première année de licence'},
            {'nom': 'Relevé de notes L2', 'description': 'Relevé de notes de la deuxième année de licence'},
            {'nom': 'Relevé de notes L3', 'description': 'Relevé de notes de la troisième année de licence'},
            {'nom': 'Attestation de réussite Licence', 'description': 'Attestation de réussite du diplôme de licence'},
            
            # Documents supplémentaires pour le Master
            {'nom': 'Diplôme de Licence', 'description': 'Diplôme de licence obtenu'},
            {'nom': 'Attestation de réussite Master', 'description': 'Attestation de réussite du diplôme de master'},
            
            # Documents supplémentaires pour le Doctorat
            {'nom': 'Diplôme de Master', 'description': 'Diplôme de master obtenu'},
            {'nom': 'Attestation de réussite Doctorat', 'description': 'Attestation de réussite du doctorat'},
        ]

        # Créer ou récupérer les types de documents
        created_docs = {}
        for doc_data in types_documents:
            doc, created = TypeDocument.objects.get_or_create(
                nom=doc_data['nom'],
                defaults={'description': doc_data['description']}
            )
            created_docs[doc_data['nom']] = doc
            if created:
                self.stdout.write(self.style.SUCCESS(f'Type de document "{doc_data["nom"]}" créé'))

        # Association des documents aux types de diplômes
        type_diplome_docs = {
            'licence': [
                ('Relevé de notes L1', 1),
                ('Relevé de notes L2', 2),
                ('Relevé de notes L3', 3),
                ('Attestation de réussite Licence', 4)
            ],
            'master': [
                ('Diplôme de Licence', 1),
                ('Attestation de réussite Master', 2)
            ],
            'doctorat': [
                ('Diplôme de Licence', 1),
                ('Diplôme de Master', 2),
                ('Attestation de réussite Doctorat', 3)
            ]
        }

        # Pour chaque type de diplôme, associer les documents requis
        for diplome_type, docs in type_diplome_docs.items():
            try:
                type_diplome = TypeDiplome.objects.get(type=diplome_type)
                
                # Supprimer les anciennes associations
                DocumentRequis.objects.filter(type_diplome=type_diplome).delete()
                
                # Créer les nouvelles associations
                for doc_name, ordre in docs:
                    DocumentRequis.objects.create(
                        type_diplome=type_diplome,
                        type_document=created_docs[doc_name],
                        ordre=ordre
                    )
                self.stdout.write(self.style.SUCCESS(
                    f'Documents requis configurés pour le diplôme {diplome_type}'
                ))
            except TypeDiplome.DoesNotExist:
                self.stdout.write(self.style.ERROR(
                    f'Type de diplôme {diplome_type} non trouvé'
                ))

        self.stdout.write(self.style.SUCCESS('Documents requis initialisés avec succès'))
