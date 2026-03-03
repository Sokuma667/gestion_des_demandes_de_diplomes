from django.db import migrations

def create_initial_data(apps, schema_editor):
    TypeDiplome = apps.get_model('demandes', 'TypeDiplome')
    DocumentRequis = apps.get_model('demandes', 'DocumentRequis')

    # Création des types de diplômes
    licence = TypeDiplome.objects.create(
        nom='licence',
        description='Licence Burkinabé - Premier cycle universitaire'
    )
    
    master = TypeDiplome.objects.create(
        nom='master',
        description='Master Burkinabé - Deuxième cycle universitaire'
    )
    
    doctorat = TypeDiplome.objects.create(
        nom='doctorat',
        description='Doctorat Burkinabé - Troisième cycle universitaire'
    )

    # Documents requis pour la Licence
    DocumentRequis.objects.create(
        type_diplome=licence,
        nom='Relevés de notes Licence 1',
        description='Relevés de notes de la première année',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=licence,
        nom='Relevés de notes Licence 2',
        description='Relevés de notes de la deuxième année',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=licence,
        nom='Relevés de notes Licence 3',
        description='Relevés de notes de la troisième année',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=licence,
        nom='Attestation de réussite du BAC',
        description='Attestation ou diplôme du baccalauréat',
        obligatoire=True
    )

    # Documents requis pour le Master
    DocumentRequis.objects.create(
        type_diplome=master,
        nom='Diplôme de Licence',
        description='Diplôme ou attestation de réussite de la Licence',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=master,
        nom='Relevés de notes Master 1',
        description='Relevés de notes de la première année de Master',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=master,
        nom='Relevés de notes Master 2',
        description='Relevés de notes de la deuxième année de Master',
        obligatoire=True
    )

    # Documents requis pour le Doctorat
    DocumentRequis.objects.create(
        type_diplome=doctorat,
        nom='Diplôme de Master',
        description='Diplôme ou attestation de réussite du Master',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=doctorat,
        nom='Attestation de soutenance',
        description='Attestation de soutenance de thèse',
        obligatoire=True
    )
    DocumentRequis.objects.create(
        type_diplome=doctorat,
        nom='Rapport de thèse',
        description='Rapport final de thèse',
        obligatoire=True
    )

def remove_initial_data(apps, schema_editor):
    TypeDiplome = apps.get_model('demandes', 'TypeDiplome')
    TypeDiplome.objects.all().delete()

class Migration(migrations.Migration):
    dependencies = [
        ('demandes', '0003_demandediplome_documentrequis_typediplome_and_more'),
    ]

    operations = [
        migrations.RunPython(create_initial_data, remove_initial_data),
    ]
