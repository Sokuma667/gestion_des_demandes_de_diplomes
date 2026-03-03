from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, CreateView, DetailView, UpdateView
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
import json

from .models import *
from .forms import *
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate
from django.contrib.auth.views import LoginView
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth import login, authenticate
from django.contrib.auth.views import LoginView
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from datetime import timedelta

from .models import Demande, TypeDocument, User, Etudiant, DemandeDiplome, DocumentSoumis
from .forms import DemandeForm, EtudiantCreationForm, AdminCreationForm, EtudiantLoginForm, AdminLoginForm, DemandeDiplomeForm, DocumentSoumisFormSet

# Vue d'accueil
def accueil(request):
    # Vérifier si l'URL demandée est /etudiant/ ou /etudiant/demande/nouvelle/
    # Si c'est le cas et que l'utilisateur n'est pas connecté, le rediriger vers la page de connexion
    referer = request.META.get('HTTP_REFERER', '')
    if not request.user.is_authenticated and ('etudiant' in referer or 'dashboard' in referer):
        messages.warning(request, "Vous devez être connecté pour accéder à cette page.")
        return redirect('login_etudiant')
    return render(request, 'demandes/accueil.html')

# Vue du tableau de bord étudiant
@login_required
def etudiant_dashboard(request):
    if not request.user.is_etudiant:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'étudiant.")
        return redirect('login_choice')
    
    try:
        etudiant = Etudiant.objects.get(user=request.user)
        
        # Récupérer les demandes de diplômes
        demandes_diplomes = DemandeDiplome.objects.filter(etudiant=etudiant).order_by('-date_demande')
        
        # Récupérer les anciennes demandes (pour rétrocompatibilité)
        anciennes_demandes = Demande.objects.filter(etudiant=etudiant).order_by('-date_demande')
        
        return render(request, 'demandes/etudiant_dashboard.html', {
            'demandes': anciennes_demandes,
            'demandes_diplomes': demandes_diplomes
        })
    except Etudiant.DoesNotExist:
        messages.error(request, "Profil étudiant non trouvé.")
        return redirect('login_choice')

# Vue du tableau de bord administrateur
@login_required(login_url='login_admin')
def admin_dashboard(request):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')


    etudiants = Etudiant.objects.all()
    
    # Récupérer toutes les demandes de diplômes
    demandes_diplomes = DemandeDiplome.objects.all().order_by('-date_demande')
    
    # Filtrage des demandes par type de diplôme
    demandes_licence = DemandeDiplome.objects.filter(
        type_diplome__type='licence'
    ).order_by('-date_demande')
    
    demandes_master = DemandeDiplome.objects.filter(
        type_diplome__type='master'
    ).order_by('-date_demande')
    
    demandes_doctorat = DemandeDiplome.objects.filter(
        type_diplome__type='doctorat'
    ).order_by('-date_demande')
    
    # Statistiques par type de diplôme et statut
    stats_diplomes = (
        DemandeDiplome.objects
        .values('type_diplome__type', 'statut')
        .annotate(total=Count('id'))
        .order_by('type_diplome__type', 'statut')
    )
    
    # Organiser les statistiques par type de diplôme
    stats_par_type = {}
    for stat in stats_diplomes:
        type_diplome = stat['type_diplome__type']
        if type_diplome not in stats_par_type:
            stats_par_type[type_diplome] = {
                'en_attente': 0,
                'en_traitement': 0,
                'terminee': 0,
                'rejetee': 0,
                'total': 0
            }
        stats_par_type[type_diplome][stat['statut']] = stat['total']
        stats_par_type[type_diplome]['total'] += stat['total']

    # Statistiques des 7 derniers jours
    date_7_jours = timezone.now() - timedelta(days=7)
    stats_recentes = DemandeDiplome.objects.filter(
        date_demande__gte=date_7_jours
    ).values('type_diplome__type').annotate(
        total=Count('id')
    ).order_by('type_diplome__type')

    context = {
        'stats_par_type': stats_par_type,

        'etudiants': etudiants,
        'demandes_diplomes': demandes_diplomes,  # Correction du nom de la variable
        'demandes_licence': demandes_licence,
        'demandes_master': demandes_master,
        'demandes_doctorat': demandes_doctorat,
        'stats_recentes': stats_recentes
    }
    
    return render(request, 'demandes/admin_dashboard.html', context)

# Détail d'une demande
@login_required
def detail_demande(request, demande_id):
    if request.user.is_admin:
        demande = get_object_or_404(Demande, id=demande_id)
    elif request.user.is_etudiant:
        etudiant = get_object_or_404(Etudiant, user=request.user)
        demande = get_object_or_404(Demande, id=demande_id, etudiant=etudiant)
    else:
        messages.error(request, "Accès refusé.")
        return redirect('login_choice')
    
    return render(request, 'demandes/detail_demande.html', {'demande': demande})

# Création d'une nouvelle demande
@login_required
def nouvelle_demande(request):
    if not request.user.is_etudiant:
        messages.error(request, "Seuls les étudiants peuvent faire des demandes de documents.")
        return redirect('login_choice')
    
    try:
        etudiant = Etudiant.objects.get(user=request.user)
    except Etudiant.DoesNotExist:
        messages.error(request, "Profil étudiant non trouvé.")
        return redirect('login_choice')
    
    if request.method == 'POST':
        form = DemandeForm(request.POST)
        if form.is_valid():
            # Récupérer le type de diplôme sélectionné
            type_diplome = form.cleaned_data.get('type_diplome')
            if not type_diplome:
                messages.error(request, "Veuillez sélectionner un type de diplôme.")
                return render(request, 'demandes/nouvelle_demande.html', {
                    'form': form,
                    'etudiant': etudiant
                })
            
            # Créer la demande de diplôme
            demande_diplome = DemandeDiplome(
                etudiant=etudiant,
                type_diplome=type_diplome,
                statut='en_attente',
                commentaire=form.cleaned_data.get('commentaire', '')
            )
            demande_diplome.save()
            
            # Traiter les documents soumis
            documents_data = {}
            
            # Récupérer les documents soumis
            for key, value in request.POST.items():
                if key.startswith('documents[') and key.endswith('][document_requis]'):
                    index = key.split('[')[1].split(']')[0]  # Peut être licence_1, master_1, etc.
                    doc_id = value
                    if doc_id:
                        documents_data[index] = int(doc_id)
            
            # Afficher les documents pour débogage
            print(f"Documents data: {documents_data}")
            print(f"FILES: {request.FILES}")
            
            # Sauvegarder les documents
            for key, value in request.FILES.items():
                if key.startswith('documents[') and key.endswith('][fichier]'):
                    index = key.split('[')[1].split(']')[0]  # Extrait licence_1, master_1, etc.
                    if index in documents_data:
                        try:
                            document_requis = DocumentRequis.objects.get(id=documents_data[index])
                            document_soumis = DocumentSoumis(
                                demande_diplome=demande_diplome,
                                document_requis=document_requis,
                                fichier=value
                            )
                            document_soumis.save()
                            print(f"Document sauvegardé avec succès: {index}, document_requis={document_requis.id}")
                        except Exception as e:
                            print(f"Erreur lors de la sauvegarde du document {index}: {e}")
            
            # Envoyer un message de succès et rediriger vers le tableau de bord
            messages.success(request, f'Votre demande de diplôme a été soumise avec succès ! Un administrateur va examiner votre demande.')
            return redirect('etudiant_dashboard')
    else:
        form = DemandeForm()
        form.fields['type_diplome'].queryset = TypeDiplome.objects.all()

    return render(request, 'demandes/nouvelle_demande.html', {
        'form': form,
        'etudiant': etudiant
    })

# Vue de choix de connexion
def login_choice(request):
    return render(request, 'registration/login_choice.html')

# Vue de connexion étudiant
class EtudiantLoginView(View):
    template_name = 'registration/login_etudiant.html'
    
    def get(self, request):
        form = EtudiantLoginForm()
        return render(request, self.template_name, {'form': form})
    
    def post(self, request):
        form = EtudiantLoginForm(data=request.POST)
        
        if form.is_valid():
            numero_ine = form.cleaned_data['numero_ine'].strip()
            password = form.cleaned_data['password']
            username = f"etudiant_{numero_ine}"
            
            # Vérifier si l'utilisateur existe
            try:
                user = User.objects.get(username=username)
                # Vérifier si c'est un étudiant
                if not user.is_etudiant:
                    messages.error(request, "Ce compte n'est pas un compte étudiant.")
                    return render(request, self.template_name, {'form': form})
                
                # Tenter l'authentification
                user = authenticate(request, username=username, password=password)
                if user is not None:
                    login(request, user)
                    return redirect('etudiant_dashboard')
                else:
                    messages.error(request, 'Mot de passe incorrect')
            except User.DoesNotExist:
                messages.error(request, "Aucun compte trouvé avec ce numéro INE. Veuillez vérifier votre numéro INE ou vous inscrire.")
            
            return render(request, self.template_name, {'form': form})
        
        # Si le formulaire n'est pas valide
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f'{error}')
        return render(request, self.template_name, {'form': form})

# Vue de connexion administrateur
class AdminLoginView(View):
    template_name = 'registration/login_admin.html'
    
    def get(self, request):
        # Si déjà connecté en tant qu'admin, rediriger vers le dashboard
        if request.user.is_authenticated and request.user.is_admin:
            return redirect('admin_dashboard')
        form = AdminLoginForm()
        return render(request, self.template_name, {'form': form})
    
    def post(self, request):
        form = AdminLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Vérifier si l'utilisateur existe
            try:
                user = User.objects.get(username=username)
                if user.check_password(password):
                    if user.is_admin:
                        login(request, user)
                        messages.success(request, 'Connexion administrateur réussie !')
                        return redirect('admin_dashboard')
                    else:
                        messages.error(request, "Ce compte n'a pas les droits administrateur.")
                else:
                    messages.error(request, "Mot de passe incorrect.")
            except User.DoesNotExist:
                # Créer l'utilisateur admin si c'est le premier accès
                if username == 'admin' and password == '1234azer':
                    user = User.objects.create_user(
                        username='admin',
                        password='1234azer'
                    )
                    user.is_admin = True
                    user.is_staff = True
                    user.is_superuser = True
                    user.save()
                    login(request, user)
                    messages.success(request, 'Compte administrateur créé et connecté !')
                    return redirect('admin_dashboard')
                else:
                    messages.error(request, "Nom d'utilisateur ou mot de passe incorrect.")
            return render(request, self.template_name, {'form': form})

# Vue d'inscription étudiant
def register_etudiant(request):
    if request.method == 'POST':
        form = EtudiantCreationForm(request.POST)
        if form.is_valid():
            try:
                # Récupérer les données du formulaire
                data = form.cleaned_data
                numero_ine = data['numero_ine'].strip()
                username = f"etudiant_{numero_ine}"
                
                # Vérifier les doublons
                if User.objects.filter(username=username).exists():
                    messages.error(request, 'Un compte existe déjà avec ce numéro INE.')
                    return render(request, 'registration/register_etudiant.html', {'form': form})
                
                if User.objects.filter(email=data['email']).exists():
                    messages.error(request, 'Cette adresse email est déjà utilisée.')
                    return render(request, 'registration/register_etudiant.html', {'form': form})
                
                # Créer l'utilisateur
                user = User.objects.create_user(
                    username=username,
                    email=data['email'],
                    password=data['password1']
                )
                user.first_name = data['prenom']
                user.last_name = data['nom']
                user.is_etudiant = True
                user.is_admin = False
                user.save()
                
                # Créer le profil étudiant
                etudiant = Etudiant.objects.create(
                    user=user,
                    numero_ine=numero_ine,
                    nom=data['nom'],
                    prenom=data['prenom'],
                    filiere=data['filiere'],
                    niveau=data['niveau'],
                    nom_universite=data['nom_universite']
                )
                print(f"Profil étudiant créé avec succès - ID: {etudiant.user.id}, INE: {numero_ine}")
                
                # Connecter l'utilisateur
                user = authenticate(request, username=username, password=data['password1'])
                if user is not None:
                    login(request, user)
                    messages.success(
                        request,
                        'Compte créé avec succès!\n'
                        f'Nom d\'utilisateur: {username}\n'
                        f'Numéro INE: {numero_ine}\n'
                        'Conservez bien ces informations pour vous connecter.'
                    )
                    return redirect('etudiant_dashboard')
                    
            except Exception as e:
                print(f"Erreur lors de la création du compte: {str(e)}")
                if 'user' in locals():
                    user.delete()
                messages.error(
                    request,
                    'Une erreur est survenue lors de la création de votre compte. Vérifiez vos informations et réessayez.'
                )
                
                # Afficher les erreurs spécifiques
                errors = form.errors.as_data()
                for field, field_errors in errors.items():
                    for error in field_errors:
                        messages.error(request, f'Erreur - {field}: {error.message}')
    else:
        form = EtudiantCreationForm()
    
    return render(request, 'registration/register_etudiant.html', {'form': form})

# Vue d'inscription administrateur
@login_required
def register_admin(request):
    if not request.user.is_admin:
        messages.error(request, "Seuls les administrateurs peuvent créer d'autres comptes administrateurs.")
        return redirect('login_choice')
    
    if request.method == 'POST':
        form = AdminCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Compte administrateur créé avec succès!')
            return redirect('admin_dashboard')
    else:
        form = AdminCreationForm()
    return render(request, 'registration/register_admin.html', {'form': form})

class DemandeDiplomeCreateView(LoginRequiredMixin, CreateView):
    model = DemandeDiplome
    form_class = DemandeDiplomeForm
    template_name = 'demandes/demande_diplome_form.html'
    success_url = reverse_lazy('mes_demandes_diplomes')

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        
        # Récupérer le type de diplôme s'il est spécifié
        type_diplome_id = self.request.GET.get('type_diplome')
        if type_diplome_id:
            try:
                type_diplome = TypeDiplome.objects.get(id=type_diplome_id)
                data['type_diplome'] = type_diplome
                
                # Récupérer les documents requis ordonnés
                documents_requis = DocumentRequis.objects.filter(
                    type_diplome=type_diplome
                ).order_by('ordre')
                
                # Initialiser le formset avec le bon nombre de formulaires
                if self.request.POST:
                    data['documents_formset'] = DocumentSoumisFormSet(
                        self.request.POST,
                        self.request.FILES,
                        initial=[{'document_requis': doc.type_document} for doc in documents_requis]
                    )
                else:
                    data['documents_formset'] = DocumentSoumisFormSet(
                        initial=[{'document_requis': doc.type_document} for doc in documents_requis]
                    )
                
                data['documents_requis'] = documents_requis
            except (TypeDiplome.DoesNotExist, ValueError):
                data['documents_formset'] = DocumentSoumisFormSet()
                data['documents_requis'] = []
        else:
            data['documents_formset'] = DocumentSoumisFormSet()
            data['documents_requis'] = []
        
        return data

    def form_valid(self, form):
        # Sauvegarder la demande de diplôme
        form.instance.etudiant = Etudiant.objects.get(user=self.request.user)
        form.instance.statut = 'en_attente'
        demande = form.save()

        # Récupérer les documents requis pour ce type de diplôme
        documents_requis = DocumentRequis.objects.filter(type_diplome=form.instance.type_diplome)

        # Traiter chaque fichier soumis
        for i, doc_requis in enumerate(documents_requis):
            file_key = f'document_{i}'
            if file_key in self.request.FILES:
                DocumentSoumis.objects.create(
                    demande_diplome=demande,
                    document_requis=doc_requis,
                    fichier=self.request.FILES[file_key]
                )

        # Sauvegarder la demande
        messages.success(self.request, 'Votre demande de diplôme a été soumise avec succès.')
        return super().form_valid(form)

class MesDemandesDiplomesView(LoginRequiredMixin, ListView):
    model = DemandeDiplome
    template_name = 'demandes/mes_demandes_diplomes.html'
    context_object_name = 'demandes'

    def get_queryset(self):
        return DemandeDiplome.objects.filter(etudiant=self.request.user.etudiant)

class DemandeDiplomeDetailView(LoginRequiredMixin, DetailView):
    model = DemandeDiplome
    template_name = 'demandes/demande_diplome_detail.html'
    context_object_name = 'demande'

    def get_queryset(self):
        if self.request.user.is_admin:
            return DemandeDiplome.objects.all()
        return DemandeDiplome.objects.filter(etudiant=self.request.user.etudiant)

class AdminDemandeDiplomeListView(UserPassesTestMixin, ListView):
    model = DemandeDiplome
    template_name = 'demandes/admin_demandes_diplomes.html'
    context_object_name = 'demandes'

    def test_func(self):
        return self.request.user.is_admin

    def get_queryset(self):
        return DemandeDiplome.objects.all().order_by('-date_demande')

class AdminDemandeDiplomeUpdateView(UserPassesTestMixin, UpdateView):
    model = DemandeDiplome
    template_name = 'demandes/admin_demande_diplome_update.html'
    fields = ['statut', 'commentaire']
    success_url = reverse_lazy('admin_demandes_diplomes')

    def test_func(self):
        return self.request.user.is_admin

@login_required(login_url='login_admin')
def accept_demande_diplome(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    if request.method == 'POST':
        try:
            demande = get_object_or_404(DemandeDiplome, id=demande_id)
            if demande.statut == 'en_attente':
                # Générer le PDF du diplôme avec WeasyPrint
                from django.template.loader import get_template
                from django.core.files.base import ContentFile
                from weasyprint import HTML
                from io import BytesIO
                
                # Préparer le contexte pour le template
                context = {
                    'etudiant': demande.etudiant,
                    'type_diplome': demande.type_diplome,
                    'date': timezone.now().strftime('%d/%m/%Y'),
                    'numero': f"DIP-{demande.id}-{timezone.now().year}"
                }
                
                # Générer le HTML du diplôme
                template = get_template('demandes/diplome_template.html')
                html_content = template.render(context)
                
                # Convertir le HTML en PDF avec WeasyPrint
                pdf_buffer = BytesIO()
                HTML(string=html_content).write_pdf(pdf_buffer)
                pdf_buffer.seek(0)
                
                # Enregistrer le PDF dans le champ diplome_pdf du modèle
                demande.diplome_pdf.save(f'diplome_{demande.id}.pdf', ContentFile(pdf_buffer.getvalue()))
                
                # Mettre à jour le statut de la demande directement à terminée
                demande.statut = 'terminee'
                demande.date_traitement = timezone.now()
                demande.save()
                
                messages.success(request, f'La demande de {demande.etudiant} a été validée. Le diplôme PDF est maintenant disponible pour téléchargement.')
            else:
                messages.warning(request, 'Cette demande ne peut pas être acceptée car elle n\'est pas en attente.')
        except Exception as e:
            messages.error(request, f'Erreur lors de l\'acceptation de la demande: {str(e)}')
    
    return redirect('admin_dashboard')

@login_required(login_url='login_admin')
def reject_demande_diplome(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    if request.method == 'POST':
        try:
            demande = get_object_or_404(DemandeDiplome, id=demande_id)
            if demande.statut == 'en_attente':
                demande.statut = 'rejetee'
                commentaire = request.POST.get('commentaire', '')
                if commentaire:
                    demande.commentaire = commentaire
                demande.save()
                messages.success(request, f'La demande a été rejetée avec succès.')
            else:
                messages.warning(request, 'Cette demande ne peut pas être rejetée car elle n\'est pas en attente.')
        except Exception as e:
            messages.error(request, f'Erreur lors du rejet de la demande: {str(e)}')
    
    return redirect('admin_dashboard')

@login_required(login_url='login_admin')
def complete_demande_diplome(request, demande_id):
    """
    Cette fonction est maintenue pour la compatibilité avec les liens existants.
    Elle redirige simplement vers accept_demande_diplome qui génère maintenant directement le diplôme.
    """
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
        
    demande = get_object_or_404(DemandeDiplome, id=demande_id)
    if demande.statut == 'en_traitement':
        # Mettre à jour le statut de la demande directement à terminée
        demande.statut = 'terminee'
        demande.date_traitement = timezone.now()
        demande.save()
        
        messages.success(request, f'La demande de {demande.etudiant} a été marquée comme terminée.')
    elif demande.statut == 'en_attente':
        # Si la demande est encore en attente, utiliser la fonction accept_demande_diplome
        if request.method != 'POST':
            # Convertir la requête GET en POST pour accept_demande_diplome
            request.method = 'POST'
        return accept_demande_diplome(request, demande_id)
    
    return redirect('admin_dashboard')

# Vues pour les actions sur les demandes
@login_required(login_url='login_admin')
def accepter_demande(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    demande = get_object_or_404(Demande, id=demande_id)
    demande.statut = 'en_traitement'
    demande.date_traitement = timezone.now()
    demande.save()
    
    messages.success(request, f"La demande de {demande.etudiant} a été acceptée et est maintenant en traitement.")
    return redirect('admin_dashboard')

@login_required(login_url='login_admin')
def rejeter_demande(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    demande = get_object_or_404(Demande, id=demande_id)
    demande.statut = 'rejetee'
    demande.date_traitement = timezone.now()
    demande.save()
    
    messages.success(request, f"La demande de {demande.etudiant} a été rejetée.")
    return redirect('admin_dashboard')

@login_required(login_url='login_admin')
def terminer_demande(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    demande = get_object_or_404(Demande, id=demande_id)
    demande.statut = 'terminee'
    demande.date_traitement = timezone.now()
    demande.save()
    
    messages.success(request, f"La demande de {demande.etudiant} a été marquée comme terminée.")
    return redirect('admin_dashboard')

# Vue pour récupérer les documents requis pour un type de diplôme
from django.http import JsonResponse

def documents_requis(request):
    # Récupérer les paramètres de la requête
    type_diplome_id = request.GET.get('type_diplome')
    type_document_id = request.GET.get('type_document')
    debug_info = {
        'params': {
            'type_diplome_id': type_diplome_id,
            'type_document_id': type_document_id
        },
        'message': 'Aucun document trouvé'
    }
    documents = []
    
    # Si on a un type_diplome_id, on l'utilise directement
    if type_diplome_id:
        try:
            type_diplome = TypeDiplome.objects.get(id=type_diplome_id)
            debug_info['type_diplome'] = {
                'id': type_diplome.id,
                'type': type_diplome.type,
                'display': type_diplome.get_type_display()
            }
            
            documents_requis = DocumentRequis.objects.filter(type_diplome=type_diplome)
            debug_info['documents_count'] = documents_requis.count()
            
            documents = [
                {
                    'id': doc.id,
                    'nom': doc.nom,
                    'obligatoire': doc.obligatoire,
                    'description': doc.description or ''
                }
                for doc in documents_requis
            ]
            
            if documents:
                debug_info['message'] = f'{len(documents)} documents trouvés pour type_diplome_id={type_diplome_id}'
        except TypeDiplome.DoesNotExist:
            debug_info['error'] = f'TypeDiplome avec id={type_diplome_id} non trouvé'
    
    # Sinon, si on a un type_document_id, on cherche le type_diplome correspondant
    elif type_document_id:
        try:
            type_document = TypeDocument.objects.get(id=type_document_id)
            debug_info['type_document'] = {
                'id': type_document.id,
                'nom': type_document.nom
            }
            
            # Si le type_document a un type_diplome associé
            if type_document.type_diplome:
                debug_info['type_diplome'] = {
                    'id': type_document.type_diplome.id,
                    'type': type_document.type_diplome.type,
                    'display': type_document.type_diplome.get_type_display()
                }
                
                documents_requis = DocumentRequis.objects.filter(type_diplome=type_document.type_diplome)
                debug_info['documents_count'] = documents_requis.count()
                
                documents = [
                    {
                        'id': doc.id,
                        'nom': doc.nom,
                        'obligatoire': doc.obligatoire,
                        'description': doc.description or ''
                    }
                    for doc in documents_requis
                ]
                
                if documents:
                    debug_info['message'] = f'{len(documents)} documents trouvés pour type_document_id={type_document_id}'
            else:
                debug_info['error'] = f'TypeDocument avec id={type_document_id} n\'a pas de type_diplome associé'
        except TypeDocument.DoesNotExist:
            debug_info['error'] = f'TypeDocument avec id={type_document_id} non trouvé'
    
    return JsonResponse({'documents': documents, 'debug': debug_info})


# Vue pour supprimer toutes les anciennes demandes
@login_required(login_url='login_admin')
def supprimer_anciennes_demandes(request):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    if request.method == 'POST':
        try:
            # Supprimer toutes les anciennes demandes (modèle Demande)
            count = Demande.objects.all().delete()[0]
            messages.success(request, f"{count} anciennes demandes ont été supprimées avec succès.")
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite lors de la suppression des demandes : {str(e)}")
    
    return redirect('admin_dashboard')

# Vue pour supprimer un compte étudiant
@login_required(login_url='login_admin')
def supprimer_etudiant(request, user_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    if request.method == 'POST':
        try:
            # Récupérer l'utilisateur et l'étudiant associé
            user = User.objects.get(id=user_id)
            etudiant = Etudiant.objects.get(user=user)
            
            # Supprimer toutes les demandes associées à l'étudiant
            Demande.objects.filter(etudiant=etudiant).delete()
            DemandeDiplome.objects.filter(etudiant=etudiant).delete()
            
            # Supprimer l'étudiant et l'utilisateur
            etudiant.delete()
            user.delete()
            
            messages.success(request, f"Le compte de l'étudiant a été supprimé avec succès.")
        except (User.DoesNotExist, Etudiant.DoesNotExist):
            messages.error(request, "Compte étudiant introuvable.")
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite lors de la suppression du compte : {str(e)}")
    
    return redirect('admin_dashboard')


# Vue pour permettre à l'étudiant de télécharger son diplôme en PDF
@login_required
def telecharger_diplome(request, demande_id):
    if not request.user.is_etudiant:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'étudiant.")
        return redirect('login_choice')
    
    try:
        etudiant = Etudiant.objects.get(user=request.user)
        demande = get_object_or_404(DemandeDiplome, id=demande_id, etudiant=etudiant)
        
        # Vérifier que la demande est terminée et que le diplôme est disponible
        if demande.statut != 'terminee' or not demande.diplome_pdf:
            messages.error(request, "Le diplôme n'est pas encore disponible pour téléchargement.")
            return redirect('mes_demandes_diplomes')
        
        # Lire le contenu du fichier PDF
        content = demande.diplome_pdf.read()
        download_filename = f'diplome_{demande.etudiant.nom}_{demande.etudiant.prenom}.pdf'
        
        # Renvoyer le fichier comme réponse HTTP avec le type MIME pour PDF
        response = HttpResponse(content, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{download_filename}"'
        return response
    
    except Etudiant.DoesNotExist:
        messages.error(request, "Profil étudiant non trouvé.")
        return redirect('login_choice')
    except Exception as e:
        messages.error(request, f"Erreur lors du téléchargement du diplôme: {str(e)}")
        return redirect('mes_demandes_diplomes')

# Vue pour vérifier les documents d'une demande de diplôme
@login_required(login_url='login_admin')
def verifier_documents_diplome(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    demande = get_object_or_404(DemandeDiplome, id=demande_id)
    
    if request.method == 'POST':
        resultat = request.POST.get('resultat_verification')
        commentaire = request.POST.get('commentaire_verification', '')
        
        # Enregistrer le résultat de la vérification
        demande.verification_documents = resultat
        if commentaire:
            demande.commentaire = commentaire
        demande.save()
        
        # Mettre à jour le statut de la demande en fonction du résultat
        if resultat == 'authentique':
            demande.statut = 'en_traitement'
            demande.save()
            messages.success(request, "Les documents ont été vérifiés et sont authentiques. La demande est maintenant en traitement.")
        elif resultat == 'non_authentique':
            demande.statut = 'rejetee'
            demande.save()
            messages.warning(request, "La demande a été rejetée car un ou plusieurs documents ne sont pas authentiques.")
        elif resultat == 'incomplet':
            messages.info(request, "Les documents sont incomplets ou illisibles. Veuillez contacter l'étudiant pour obtenir des documents complémentaires.")
    
    return redirect('admin_dashboard')

# Vue pour récupérer les documents requis
@login_required
def get_documents_requis(request):
    print("Début de get_documents_requis")
    print(f"Méthode de la requête : {request.method}")
    print(f"Paramètres GET : {request.GET}")
    
    try:
        type_diplome_id = request.GET.get('type_diplome')
        print(f"Type de diplôme ID reçu : {type_diplome_id}")
        
        if not type_diplome_id:
            print("Erreur : ID du type de diplôme manquant")
            return JsonResponse({'error': 'Type de diplôme non spécifié'}, status=400)
        
        # Vérifier si le type de diplôme existe
        type_diplome = TypeDiplome.objects.get(id=type_diplome_id)
        print(f"Type de diplôme trouvé : {type_diplome.get_type_display()}")
        
        # Récupérer les documents requis
        from demandes.models import DocumentRequis
        documents_requis = DocumentRequis.objects.select_related('type_document').filter(type_diplome=type_diplome)
        print(f"Nombre de documents requis trouvés : {documents_requis.count()}")
        
        # Si aucun document requis n'est trouvé, initialiser les documents par défaut
        if not documents_requis.exists():
            print("Aucun document requis trouvé, initialisation des documents par défaut...")
            from django.core.management import call_command
            call_command('init_documents_requis')
            
            # Récupérer à nouveau les documents requis
            documents_requis = DocumentRequis.objects.select_related('type_document').filter(type_diplome=type_diplome)
            print(f"Après initialisation : {documents_requis.count()} documents requis")
        
        # Construire la réponse
        documents = [{
            'id': doc.type_document.id,
            'nom': doc.type_document.nom,
            'description': doc.type_document.description,
            'obligatoire': doc.obligatoire
        } for doc in documents_requis]
        
        response_data = {
            'type_diplome': {
                'id': type_diplome.id,
                'type': type_diplome.type,
                'nom': type_diplome.get_type_display(),
                'description': type_diplome.description
            },
            'documents': documents
        }
        
        print(f"Réponse prête avec {len(documents)} documents")
        return JsonResponse(response_data)
        
    except TypeDiplome.DoesNotExist:
        error_msg = f"Type de diplôme {type_diplome_id} non trouvé"
        print(f"Erreur : {error_msg}")
        return JsonResponse({'error': error_msg}, status=404)
    
    except Exception as e:
        import traceback
        error_msg = str(e)
        print(f"Erreur inattendue : {error_msg}")
        print("Traceback :")
        print(traceback.format_exc())
        return JsonResponse({'error': error_msg}, status=500)

# Vue pour vérifier l'authenticité des documents
@login_required(login_url='login_admin')
def verifier_documents(request, demande_id):
    if not request.user.is_admin:
        messages.error(request, "Accès refusé. Vous devez être connecté en tant qu'administrateur.")
        return redirect('login_admin')
    
    demande = get_object_or_404(DemandeDiplome, id=demande_id)
    
    if request.method == 'POST':
        resultat = request.POST.get('resultat_verification')
        commentaire = request.POST.get('commentaire_verification', '')
        
        # Enregistrer le résultat de la vérification
        demande.verification_documents = resultat
        demande.commentaire_verification = commentaire
        demande.date_verification = timezone.now()
        demande.save()
        
        # Mettre à jour le statut de la demande en fonction du résultat
        if resultat == 'authentique':
            messages.success(request, "Les documents ont été vérifiés et sont authentiques.")
        elif resultat == 'non_authentique':
            demande.statut = 'rejetee'
            demande.date_traitement = timezone.now()
            demande.save()
            messages.warning(request, "La demande a été rejetée car un ou plusieurs documents ne sont pas authentiques.")
        elif resultat == 'incomplet':
            messages.info(request, "Les documents sont incomplets ou illisibles. Veuillez contacter l'étudiant pour obtenir des documents complémentaires.")
    
    return redirect('admin_dashboard')
