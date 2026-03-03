from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    
    # URLs pour le choix de connexion et l'authentification
    path('login/', views.login_choice, name='login_choice'),
    path('login/etudiant/', views.EtudiantLoginView.as_view(), name='login_etudiant'),
    path('login/admin/', views.AdminLoginView.as_view(), name='login_admin'),
    path('logout/', auth_views.LogoutView.as_view(next_page='accueil'), name='logout'),
    
    # URLs pour l'inscription
    path('register/etudiant/', views.register_etudiant, name='register_etudiant'),
    path('register/admin/', views.register_admin, name='register_admin'),
    
    # URLs pour le tableau de bord étudiant - toutes ces URLs sont protégées
    path('etudiant/', views.etudiant_dashboard, name='etudiant_dashboard'),
    path('etudiant/demande/nouvelle/', views.DemandeDiplomeCreateView.as_view(), name='nouvelle_demande'),
    path('etudiant/demande/<int:demande_id>/', views.detail_demande, name='detail_demande'),
    
    # URLs pour le tableau de bord admin
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    
    # URLs pour les actions sur les demandes
    path('demande/<int:demande_id>/accepter/', views.accepter_demande, name='accepter_demande'),
    path('demande/<int:demande_id>/rejeter/', views.rejeter_demande, name='rejeter_demande'),
    path('demande/<int:demande_id>/terminer/', views.terminer_demande, name='terminer_demande'),
    
    # URLs pour la réinitialisation du mot de passe
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
    
    # URLs pour les vues de gestion des demandes de diplômes
    path('demande-diplome/create/', views.DemandeDiplomeCreateView.as_view(), name='nouvelle_demande_diplome'),
    path('get-documents-requis/', views.get_documents_requis, name='get_documents_requis'),
    path('mes-demandes-diplomes/', views.MesDemandesDiplomesView.as_view(), name='mes_demandes_diplomes'),
    path('demande-diplome/<int:pk>/', views.DemandeDiplomeDetailView.as_view(), name='demande_diplome_detail'),
    path('gestion/demandes-diplomes/', views.AdminDemandeDiplomeListView.as_view(), name='admin_demandes_diplomes'),
    path('gestion/demande-diplome/<int:pk>/update/', views.AdminDemandeDiplomeUpdateView.as_view(), name='admin_demande_diplome_update'),
    path('gestion/demande-diplome/<int:demande_id>/accept/', views.accept_demande_diplome, name='admin_accept_demande_diplome'),
    path('gestion/demande-diplome/<int:demande_id>/reject/', views.reject_demande_diplome, name='admin_reject_demande_diplome'),
    path('gestion/demande-diplome/<int:demande_id>/complete/', views.complete_demande_diplome, name='admin_complete_demande_diplome'),
    
    # URL pour récupérer les documents requis par type de diplôme
    path('documents-requis/', views.documents_requis, name='documents_requis'),
    
    # URLs pour la gestion des étudiants et la vérification des documents
    path('gestion/etudiant/<int:user_id>/supprimer/', views.supprimer_etudiant, name='supprimer_etudiant'),
    path('gestion/demande-diplome/<int:demande_id>/verifier-documents/', views.verifier_documents, name='verifier_documents'),
    path('gestion/demande-diplome/<int:demande_id>/verifier-documents-diplome/', views.verifier_documents_diplome, name='verifier_documents_diplome'),
    path('gestion/supprimer-anciennes-demandes/', views.supprimer_anciennes_demandes, name='supprimer_anciennes_demandes'),
    
    # URL pour le téléchargement du diplôme
    path('etudiant/demande-diplome/<int:demande_id>/telecharger-diplome/', views.telecharger_diplome, name='telecharger_diplome'),
]
