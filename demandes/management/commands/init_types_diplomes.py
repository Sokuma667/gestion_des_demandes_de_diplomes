from django.core.management.base import BaseCommand
from demandes.models import TypeDiplome

class Command(BaseCommand):
    help = 'Initialise les types de diplômes'

    def handle(self, *args, **kwargs):
        # Création des types de diplômes
        types_diplomes = [
            {'type': 'licence', 'description': 'Diplôme de Licence', 'delai_traitement': 14},
            {'type': 'master', 'description': 'Diplôme de Master', 'delai_traitement': 14},
            {'type': 'doctorat', 'description': 'Diplôme de Doctorat', 'delai_traitement': 21},
        ]

        for type_data in types_diplomes:
            TypeDiplome.objects.get_or_create(
                type=type_data['type'],
                defaults={
                    'description': type_data['description'],
                    'delai_traitement': type_data['delai_traitement']
                }
            )
            self.stdout.write(self.style.SUCCESS(f'Type de diplôme "{type_data["type"]}" créé avec succès'))
