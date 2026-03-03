from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    is_etudiant = models.BooleanField('Statut étudiant', default=False)
    is_admin = models.BooleanField('Statut administrateur', default=False)

class Etudiant(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    numero_ine = models.CharField(max_length=20, unique=True)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    filiere = models.CharField(max_length=100)
    NIVEAU_CHOICES = [
        ('master1', 'Master 1'),
        ('master2', 'Master 2'),
        ('doctorat', 'Doctorat')
    ]
    niveau = models.CharField(
        max_length=50,
        choices=NIVEAU_CHOICES,
        verbose_name='Niveau d\'études'
    )
    nom_universite = models.CharField(max_length=200, default="Université Nationale du Burkina-Faso")
    date_inscription = models.DateField(auto_now_add=True)

    def __str__(self):
        return f'{self.nom} {self.prenom}'

class TypeDocument(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    
    def __str__(self):
        return self.nom

class TypeDiplome(models.Model):
    DIPLOME_CHOICES = [
        ('licence', 'Licence'),
        ('master', 'Master'),
        ('doctorat', 'Doctorat'),
    ]
    
    type = models.CharField(max_length=20, choices=DIPLOME_CHOICES, default='licence')
    description = models.TextField(blank=True, null=True)
    delai_traitement = models.PositiveIntegerField(help_text="Délai de traitement en jours", default=14)
    documents = models.ManyToManyField(TypeDocument, through='DocumentRequis')
    
    def __str__(self):
        return self.get_type_display()

class DocumentRequis(models.Model):
    type_diplome = models.ForeignKey(TypeDiplome, on_delete=models.CASCADE, related_name='documents_requis_list')
    type_document = models.ForeignKey(TypeDocument, on_delete=models.CASCADE, null=True, blank=True)
    ordre = models.IntegerField(default=0)
    obligatoire = models.BooleanField(default=True, help_text="Indique si le document est obligatoire pour la demande")
    
    class Meta:
        ordering = ['ordre']
        unique_together = ['type_diplome', 'type_document']
        
    def __str__(self):
        if self.type_document:
            return f'{self.type_document.nom} - {self.type_diplome}'
        return f'Document non spécifié - {self.type_diplome}'

class Demande(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('en_traitement', 'En traitement'),
        ('terminee', 'Terminée'),
        ('rejetee', 'Rejetée'),
    ]
    
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE)
    type_document = models.ForeignKey(TypeDocument, on_delete=models.CASCADE)
    date_demande = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    commentaire = models.TextField(blank=True, null=True)
    document_pdf = models.FileField(upload_to='documents/', blank=True, null=True)
    
    def __str__(self):
        return f'Demande de {self.etudiant.user.username} - {self.type_document.nom} ({self.statut})'



class DemandeDiplome(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('en_traitement', 'En traitement'),
        ('terminee', 'Terminée'),
        ('rejetee', 'Rejetée'),
    ]
    
    VERIFICATION_CHOICES = [
        ('authentique', 'Documents authentiques'),
        ('non_authentique', 'Documents non authentiques'),
        ('incomplet', 'Documents incomplets ou illisibles'),
    ]
    
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE)
    type_diplome = models.ForeignKey(TypeDiplome, on_delete=models.CASCADE)
    date_demande = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(blank=True, null=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    commentaire = models.TextField(blank=True, null=True)
    diplome_pdf = models.FileField(upload_to='diplomes/', blank=True, null=True)
    
    # Champs pour la vérification d'authenticité des documents
    verification_documents = models.CharField(max_length=20, choices=VERIFICATION_CHOICES, blank=True, null=True)
    commentaire_verification = models.TextField(blank=True, null=True)
    date_verification = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f'Demande de {self.type_diplome} - {self.etudiant} ({self.statut})'

class DocumentSoumis(models.Model):
    demande_diplome = models.ForeignKey(DemandeDiplome, on_delete=models.CASCADE, related_name='documents_soumis')
    document_requis = models.ForeignKey(DocumentRequis, on_delete=models.CASCADE)
    fichier = models.FileField(upload_to='documents_diplomes/')
    date_soumission = models.DateTimeField(auto_now_add=True)
    est_verifie = models.BooleanField(default=False)
    est_authentique = models.BooleanField(default=False)
    commentaire_verification = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f'{self.document_requis.nom} - {self.demande_diplome}'
    
    def clean(self):
        from django.core.exceptions import ValidationError
        import os
        
        # Vérifier que le fichier est bien un PDF
        if self.fichier:
            ext = os.path.splitext(self.fichier.name)[1]
            if ext.lower() != '.pdf':
                raise ValidationError('Seuls les fichiers PDF sont acceptés.')
