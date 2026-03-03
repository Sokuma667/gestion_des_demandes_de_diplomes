from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User, Etudiant, Demande, TypeDocument, DemandeDiplome, DocumentSoumis

class DemandeForm(forms.ModelForm):
    class Meta:
        model = DemandeDiplome
        fields = ['type_diplome', 'commentaire']
        widgets = {
            'type_diplome': forms.Select(attrs={'class': 'form-control'}),
            'commentaire': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Précisez ici toute information supplémentaire concernant votre demande...'}),
        }

class EtudiantCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')
    nom = forms.CharField(max_length=100, label='Nom')
    prenom = forms.CharField(max_length=100, label='Prénom')
    numero_ine = forms.CharField(max_length=20, label='Numéro INE', 
                              help_text="Vous utiliserez ce numéro pour vous connecter. Veuillez le noter.")
    filiere = forms.CharField(max_length=100, label='Filière')
    nom_universite = forms.CharField(
        max_length=200,
        label='Nom de votre université',
        required=True
    )
    niveau = forms.ChoiceField(
        choices=[
            ('master1', 'Master 1'),
            ('master2', 'Master 2'),
            ('doctorat', 'Doctorat')
        ],
        label='Niveau d\'études',
        help_text='Sélectionnez votre niveau d\'études actuel'
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['numero_ine', 'nom', 'prenom', 'email', 'filiere', 'niveau', 'nom_universite', 'password1', 'password2']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Supprimer le champ username du formulaire car il sera généré automatiquement
        if 'username' in self.fields:
            del self.fields['username']
            
        # Ajouter des messages d'aide pour les mots de passe
        self.fields['password1'].help_text = "Choisissez un mot de passe sécurisé que vous pourrez retenir."
        self.fields['password2'].help_text = "Confirmez votre mot de passe en le saisissant à nouveau."
        
        # Ajouter la classe Bootstrap à tous les champs
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.EmailInput, forms.PasswordInput)):
                field.widget.attrs.update({'class': 'form-control'})
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'form-select'})

    def clean_numero_ine(self):
        numero_ine = self.cleaned_data.get('numero_ine')
        if not numero_ine:
            raise forms.ValidationError("Le numéro INE est obligatoire.")
            
        # Nettoyer le numéro INE (supprimer les espaces, etc.)
        numero_ine = numero_ine.strip()
        
        if Etudiant.objects.filter(numero_ine=numero_ine).exists():
            raise forms.ValidationError("Ce numéro INE est déjà utilisé.")
        return numero_ine
        
    def save(self, commit=True):
        user = super().save(commit=False)
        # Générer automatiquement un nom d'utilisateur à partir du numéro INE
        numero_ine = self.cleaned_data['numero_ine'].strip()
        user.username = f"etudiant_{numero_ine}"
        user.email = self.cleaned_data['email']
        user.is_etudiant = True
        
        if commit:
            # Sauvegarder l'utilisateur
            user.save()
            
            # Créer l'objet Etudiant associé
            etudiant = Etudiant.objects.create(
                user=user,
                nom=self.cleaned_data['nom'],
                prenom=self.cleaned_data['prenom'],
                numero_ine=numero_ine,  # Utiliser le numéro INE nettoyé
                filiere=self.cleaned_data['filiere'],
                niveau=self.cleaned_data['niveau'],
                nom_universite=self.cleaned_data.get('nom_universite') or None
            )
            
            # S'assurer que l'objet Etudiant est bien créé
            print(f"Etudiant créé: {etudiant.id}, Nom: {etudiant.nom}, INE: {etudiant.numero_ine}")
        
        return user

class AdminCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_admin = True
        user.is_staff = True
        if commit:
            user.save()
        return user

class EtudiantLoginForm(forms.Form):
    numero_ine = forms.CharField(
        label='Numéro INE',
        widget=forms.TextInput(attrs={
            'autofocus': True,
            'class': 'form-control',
            'placeholder': 'Entrez votre numéro INE'
        })
    )
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Entrez votre mot de passe'
        })
    )

    def clean_numero_ine(self):
        numero_ine = self.cleaned_data.get('numero_ine', '').strip()
        if not numero_ine:
            raise forms.ValidationError('Le numéro INE est obligatoire')
        return numero_ine

class AdminLoginForm(forms.Form):
    username = forms.CharField(label="Nom d'utilisateur")
    password = forms.CharField(label='Mot de passe', widget=forms.PasswordInput)
    
    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')
        
        if not username or not password:
            raise forms.ValidationError("Veuillez remplir tous les champs.")
            
        return cleaned_data

class DemandeDiplomeForm(forms.ModelForm):
    class Meta:
        model = DemandeDiplome
        fields = ['type_diplome']
        widgets = {
            'type_diplome': forms.Select(attrs={'class': 'form-control'}),
        }

class DocumentSoumisForm(forms.ModelForm):
    class Meta:
        model = DocumentSoumis
        fields = ['document_requis', 'fichier']
        widgets = {
            'document_requis': forms.Select(attrs={'class': 'form-control'}),
            'fichier': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'}),
        }
    
    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')
        if fichier:
            import os
            from django.core.exceptions import ValidationError
            
            # Vérifier l'extension du fichier
            ext = os.path.splitext(fichier.name)[1]
            if ext.lower() != '.pdf':
                raise ValidationError("Seuls les fichiers PDF sont acceptés.")
            
            # Vérifier la taille du fichier (5MB max)
            if fichier.size > 5 * 1024 * 1024:  # 5MB en octets
                raise ValidationError("La taille du fichier ne doit pas dépasser 5MB.")
                
        return fichier

DocumentSoumisFormSet = forms.inlineformset_factory(
    DemandeDiplome,
    DocumentSoumis,
    form=DocumentSoumisForm,
    extra=0,
    min_num=1,
    validate_min=True,
    can_delete=False
)
