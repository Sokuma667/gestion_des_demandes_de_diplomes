from django.db import migrations

def add_default_document_types(apps, schema_editor):
    TypeDocument = apps.get_model('demandes', 'TypeDocument')
    default_types = [
        {
            'nom': 'Attestation de réussite',
            'description': 'Document attestant de la réussite à un diplôme ou une année d\'études',
            'delai_traitement': 5
        },
        {
            'nom': 'Relevé de notes',
            'description': 'Document détaillant les notes obtenues lors d\'une période d\'études',
            'delai_traitement': 3
        },
        {
            'nom': 'Certificat de scolarité',
            'description': 'Document attestant de l\'inscription en tant qu\'étudiant',
            'delai_traitement': 1
        },
        {
            'nom': 'Diplôme',
            'description': 'Document officiel certifiant l\'obtention d\'un diplôme',
            'delai_traitement': 10
        }
    ]
    
    for type_doc in default_types:
        TypeDocument.objects.create(**type_doc)

def remove_default_document_types(apps, schema_editor):
    TypeDocument = apps.get_model('demandes', 'TypeDocument')
    TypeDocument.objects.all().delete()

class Migration(migrations.Migration):
    dependencies = [
        ('demandes', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(add_default_document_types, remove_default_document_types),
    ]
