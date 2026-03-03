from django.db import models
from django.contrib.auth.models import User

class Demande(models.Model):
    TYPE_DOCUMENT = [
        ('attestation', 'Attestation de scolarité'),
        ('diplome', 'Diplôme'),
    ]

    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('validee', 'Validée'),
        ('refusee', 'Refusée'),
    ]

    etudiant = models.ForeignKey(User, on_delete=models.CASCADE)
    type_document = models.CharField(max_length=20, choices=TYPE_DOCUMENT)
    date_demande = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')

    def __str__(self):
        return f"{self.etudiant.username} - {self.type_document} - {self.statut}"

# Create your models here.
